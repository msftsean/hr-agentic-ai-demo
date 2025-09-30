"""
Data Retrieval Agent

This module implements the data retrieval agent responsible for accessing
and processing geospatial data from various sources including mock Azure services.
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timezone
import asyncio
import json
import hashlib
from pathlib import Path

import structlog
import geojson
import geopandas as gpd
from shapely.geometry import Point, Polygon, shape
from shapely.ops import transform
import pyproj
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)


class GeospatialQuery(BaseModel):
    """Represents a geospatial query request."""
    query_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query_text: str
    spatial_filter: Optional[Dict[str, Any]] = None
    temporal_filter: Optional[Dict[str, Any]] = None
    data_sources: List[str] = Field(default_factory=list)
    max_results: int = 100
    include_metadata: bool = True


class GeospatialDataResult(BaseModel):
    """Represents the result of a geospatial data query."""
    query_id: str
    data_type: str
    features: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    source: str
    timestamp: datetime
    cache_hit: bool = False


class DataQualityMetrics(BaseModel):
    """Metrics for assessing data quality."""
    completeness_score: float
    accuracy_score: float
    consistency_score: float
    timeliness_score: float
    overall_score: float
    issues: List[str] = Field(default_factory=list)


class GeospatialProcessor:
    """Handles geospatial data processing and transformation."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="geospatial_processor")
        
        # Initialize coordinate reference systems
        self.source_crs = pyproj.CRS.from_epsg(4326)  # WGS84
        self.target_crs = pyproj.CRS.from_epsg(3857)  # Web Mercator
        self.transformer = pyproj.Transformer.from_crs(
            self.source_crs, self.target_crs, always_xy=True
        )

    async def process_geojson(self, geojson_data: Dict[str, Any], 
                            query: GeospatialQuery) -> GeospatialDataResult:
        """
        Process GeoJSON data according to query parameters.
        
        Args:
            geojson_data: Raw GeoJSON data
            query: The geospatial query request
            
        Returns:
            Processed geospatial data result
        """
        self.logger.info("Processing GeoJSON data", 
                        query_id=query.query_id,
                        feature_count=len(geojson_data.get('features', [])))
        
        try:
            # Validate GeoJSON structure
            if not geojson.is_valid(geojson_data):
                raise ValueError("Invalid GeoJSON structure")
            
            # Convert to GeoDataFrame for processing
            gdf = gpd.GeoDataFrame.from_features(geojson_data['features'])
            
            # Apply spatial filtering if specified
            if query.spatial_filter:
                gdf = await self._apply_spatial_filter(gdf, query.spatial_filter)
            
            # Apply temporal filtering if specified
            if query.temporal_filter:
                gdf = await self._apply_temporal_filter(gdf, query.temporal_filter)
            
            # Limit results
            if len(gdf) > query.max_results:
                gdf = gdf.head(query.max_results)
                self.logger.warning("Results truncated to max_results",
                                  original_count=len(gdf),
                                  max_results=query.max_results)
            
            # Convert back to GeoJSON features
            features = json.loads(gdf.to_json())['features']
            
            # Generate metadata
            metadata = await self._generate_metadata(gdf, query)
            
            result = GeospatialDataResult(
                query_id=query.query_id,
                data_type="geojson",
                features=features,
                metadata=metadata,
                source="geojson_processor",
                timestamp=datetime.now(timezone.utc)
            )
            
            self.logger.info("GeoJSON processing completed",
                           query_id=query.query_id,
                           result_count=len(features))
            
            return result
            
        except Exception as e:
            self.logger.error("GeoJSON processing failed",
                            query_id=query.query_id,
                            error=str(e))
            raise

    async def _apply_spatial_filter(self, gdf: gpd.GeoDataFrame, 
                                  spatial_filter: Dict[str, Any]) -> gpd.GeoDataFrame:
        """Apply spatial filtering to GeoDataFrame."""
        filter_type = spatial_filter.get('type')
        
        if filter_type == 'bbox':
            # Bounding box filter
            bbox = spatial_filter['coordinates']
            bbox_polygon = Polygon([
                (bbox[0], bbox[1]),  # min_x, min_y
                (bbox[2], bbox[1]),  # max_x, min_y
                (bbox[2], bbox[3]),  # max_x, max_y
                (bbox[0], bbox[3]),  # min_x, max_y
                (bbox[0], bbox[1])   # close polygon
            ])
            return gdf[gdf.geometry.intersects(bbox_polygon)]
            
        elif filter_type == 'point_radius':
            # Point with radius filter
            center = Point(spatial_filter['center'])
            radius = spatial_filter['radius']
            # Convert radius from meters to degrees (approximate)
            radius_degrees = radius / 111000  # rough conversion
            buffer_area = center.buffer(radius_degrees)
            return gdf[gdf.geometry.intersects(buffer_area)]
            
        elif filter_type == 'polygon':
            # Custom polygon filter
            polygon = shape(spatial_filter['geometry'])
            return gdf[gdf.geometry.intersects(polygon)]
        
        return gdf

    async def _apply_temporal_filter(self, gdf: gpd.GeoDataFrame,
                                   temporal_filter: Dict[str, Any]) -> gpd.GeoDataFrame:
        """Apply temporal filtering to GeoDataFrame."""
        time_field = temporal_filter.get('field', 'timestamp')
        
        if time_field not in gdf.columns:
            self.logger.warning("Temporal field not found", field=time_field)
            return gdf
        
        start_time = temporal_filter.get('start')
        end_time = temporal_filter.get('end')
        
        if start_time:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            gdf = gdf[gdf[time_field] >= start_dt]
        
        if end_time:
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            gdf = gdf[gdf[time_field] <= end_dt]
        
        return gdf

    async def _generate_metadata(self, gdf: gpd.GeoDataFrame, 
                               query: GeospatialQuery) -> Dict[str, Any]:
        """Generate metadata for the processed data."""
        bounds = gdf.bounds
        
        metadata = {
            'feature_count': len(gdf),
            'geometry_types': gdf.geometry.geom_type.value_counts().to_dict(),
            'spatial_bounds': {
                'min_x': float(bounds.minx.min()),
                'min_y': float(bounds.miny.min()),
                'max_x': float(bounds.maxx.max()),
                'max_y': float(bounds.maxy.max())
            } if not bounds.empty else None,
            'crs': str(gdf.crs) if gdf.crs else 'EPSG:4326',
            'columns': list(gdf.columns),
            'processing_time': datetime.now(timezone.utc).isoformat(),
            'query_parameters': query.dict()
        }
        
        return metadata


class AzureConnector:
    """Base class for Azure service connectors."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="azure_connector")

    async def health_check(self) -> Dict[str, Any]:
        """Check the health of the Azure service connection."""
        raise NotImplementedError


class ADLSConnector(AzureConnector):
    """Connector for Azure Data Lake Storage (mocked)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_path = Path(config.get('mock_adls_base_path', './data/mock_adls'))
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="adls_connector")

    async def list_files(self, container: str, prefix: str = "") -> List[str]:
        """List files in a container with optional prefix filter."""
        container_path = self.base_path / container
        if not container_path.exists():
            return []
        
        files = []
        for file_path in container_path.rglob("*"):
            if file_path.is_file():
                relative_path = file_path.relative_to(container_path)
                if str(relative_path).startswith(prefix):
                    files.append(str(relative_path))
        
        self.logger.debug("Listed ADLS files", 
                         container=container, 
                         prefix=prefix, 
                         count=len(files))
        return files

    async def read_file(self, container: str, file_path: str) -> bytes:
        """Read file contents from ADLS."""
        full_path = self.base_path / container / file_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {container}/{file_path}")
        
        content = full_path.read_bytes()
        self.logger.debug("Read ADLS file", 
                         container=container, 
                         file_path=file_path, 
                         size=len(content))
        return content

    async def read_json_file(self, container: str, file_path: str) -> Dict[str, Any]:
        """Read and parse JSON file from ADLS."""
        content = await self.read_file(container, file_path)
        return json.loads(content.decode('utf-8'))

    async def health_check(self) -> Dict[str, Any]:
        """Check ADLS connector health."""
        return {
            'service': 'ADLS',
            'status': 'healthy',
            'base_path': str(self.base_path),
            'accessible': self.base_path.exists()
        }


class CognitiveSearchConnector(AzureConnector):
    """Connector for Azure Cognitive Search (mocked)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.index_path = Path(config.get('mock_search_index_path', './data/mock_search_indexes'))
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="cognitive_search_connector")
        
        # Initialize in-memory search index
        self.search_index = {}
        asyncio.create_task(self._load_search_indexes())

    async def _load_search_indexes(self) -> None:
        """Load search indexes from disk."""
        for index_file in self.index_path.glob("*.json"):
            index_name = index_file.stem
            try:
                with open(index_file, 'r', encoding='utf-8') as f:
                    self.search_index[index_name] = json.load(f)
                self.logger.info("Loaded search index", index=index_name)
            except Exception as e:
                self.logger.error("Failed to load search index", 
                                index=index_name, error=str(e))

    async def search(self, index_name: str, query: str, 
                    filters: Optional[Dict[str, Any]] = None,
                    top: int = 50) -> Dict[str, Any]:
        """Perform search query against the specified index."""
        if index_name not in self.search_index:
            raise ValueError(f"Search index '{index_name}' not found")
        
        index_data = self.search_index[index_name]
        documents = index_data.get('documents', [])
        
        # Simple text search implementation
        results = []
        for doc in documents:
            if self._matches_query(doc, query, filters):
                results.append(doc)
        
        # Sort by relevance (simplified)
        results = sorted(results, key=lambda x: self._calculate_relevance(x, query), reverse=True)
        
        # Limit results
        results = results[:top]
        
        search_result = {
            'value': results,
            'count': len(results),
            'query': query,
            'index': index_name,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.info("Search completed", 
                        index=index_name, 
                        query=query, 
                        results=len(results))
        
        return search_result

    def _matches_query(self, document: Dict[str, Any], query: str,
                      filters: Optional[Dict[str, Any]]) -> bool:
        """Check if document matches search query and filters."""
        # Simple text matching
        doc_text = ' '.join(str(v) for v in document.values() if isinstance(v, (str, int, float)))
        query_words = query.lower().split()
        doc_text_lower = doc_text.lower()
        
        text_match = any(word in doc_text_lower for word in query_words)
        
        # Apply filters if provided
        if filters:
            for field, value in filters.items():
                if field in document and document[field] != value:
                    return False
        
        return text_match

    def _calculate_relevance(self, document: Dict[str, Any], query: str) -> float:
        """Calculate simple relevance score for document."""
        doc_text = ' '.join(str(v) for v in document.values() if isinstance(v, (str, int, float)))
        query_words = query.lower().split()
        doc_text_lower = doc_text.lower()
        
        matches = sum(1 for word in query_words if word in doc_text_lower)
        return matches / len(query_words) if query_words else 0

    async def health_check(self) -> Dict[str, Any]:
        """Check Cognitive Search connector health."""
        return {
            'service': 'Cognitive Search',
            'status': 'healthy',
            'indexes': list(self.search_index.keys()),
            'total_documents': sum(len(idx.get('documents', [])) 
                                 for idx in self.search_index.values())
        }


class DataValidator:
    """Validates data quality and integrity."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="data_validator")

    async def validate_geojson(self, data: Dict[str, Any]) -> DataQualityMetrics:
        """Validate GeoJSON data quality."""
        issues = []
        
        # Check basic structure
        if not isinstance(data, dict):
            issues.append("Data is not a valid dictionary")
            
        if 'type' not in data:
            issues.append("Missing 'type' field")
        elif data['type'] != 'FeatureCollection':
            issues.append(f"Unexpected type: {data['type']}")
        
        features = data.get('features', [])
        if not features:
            issues.append("No features found")
        
        # Validate individual features
        valid_features = 0
        for i, feature in enumerate(features):
            if self._validate_feature(feature):
                valid_features += 1
            else:
                issues.append(f"Invalid feature at index {i}")
        
        # Calculate quality scores
        completeness = 1.0 if features else 0.0
        accuracy = valid_features / len(features) if features else 0.0
        consistency = 1.0  # Simplified for demo
        timeliness = 1.0   # Simplified for demo
        
        overall = (completeness + accuracy + consistency + timeliness) / 4
        
        metrics = DataQualityMetrics(
            completeness_score=completeness,
            accuracy_score=accuracy,
            consistency_score=consistency,
            timeliness_score=timeliness,
            overall_score=overall,
            issues=issues
        )
        
        self.logger.info("Data validation completed", 
                        overall_score=overall,
                        issues_count=len(issues))
        
        return metrics

    def _validate_feature(self, feature: Dict[str, Any]) -> bool:
        """Validate individual GeoJSON feature."""
        if not isinstance(feature, dict):
            return False
        
        if feature.get('type') != 'Feature':
            return False
        
        geometry = feature.get('geometry')
        if not geometry or not isinstance(geometry, dict):
            return False
        
        if 'type' not in geometry or 'coordinates' not in geometry:
            return False
        
        return True


class DataRetrievalAgent:
    """Main Data Retrieval Agent coordinating all data operations."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="data_retrieval_agent")
        
        # Initialize components
        self.geospatial_processor = GeospatialProcessor(config)
        self.adls_connector = ADLSConnector(config)
        self.search_connector = CognitiveSearchConnector(config)
        self.data_validator = DataValidator(config)
        
        # Cache for processed data
        self.cache = {}
        self.cache_ttl = config.get('cache_ttl', 3600)  # 1 hour default

    async def execute_action(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a data retrieval action."""
        self.logger.info("Executing data retrieval action", action=action)
        
        action_map = {
            'retrieve_geospatial_data': self._retrieve_geospatial_data,
            'search_spatial_index': self._search_spatial_index,
            'validate_data_quality': self._validate_data_quality,
            'health_check': self._health_check
        }
        
        if action not in action_map:
            raise ValueError(f"Unknown action: {action}")
        
        return await action_map[action](parameters)

    async def _retrieve_geospatial_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve geospatial data from various sources."""
        query = GeospatialQuery(**params)
        
        # Check cache first
        cache_key = self._generate_cache_key(query)
        if cache_key in self.cache:
            cached_result = self.cache[cache_key]
            if self._is_cache_valid(cached_result):
                cached_result.cache_hit = True
                return cached_result.dict()
        
        # Retrieve from data sources
        results = []
        
        for source in query.data_sources:
            if source == 'geojson':
                result = await self._retrieve_from_geojson(query)
                results.append(result)
            elif source == 'adls':
                result = await self._retrieve_from_adls(query)
                results.append(result)
        
        # Combine results
        combined_result = self._combine_results(results, query)
        
        # Cache result
        self.cache[cache_key] = combined_result
        
        return combined_result.dict()

    async def _retrieve_from_geojson(self, query: GeospatialQuery) -> GeospatialDataResult:
        """Retrieve data from GeoJSON files."""
        # Load GeoJSON data from ADLS
        try:
            geojson_data = await self.adls_connector.read_json_file('geojson', 'combined_features.json')
            return await self.geospatial_processor.process_geojson(geojson_data, query)
        except FileNotFoundError:
            # Return empty result if file not found
            return GeospatialDataResult(
                query_id=query.query_id,
                data_type="geojson",
                features=[],
                metadata={'error': 'GeoJSON file not found'},
                source="geojson",
                timestamp=datetime.now(timezone.utc)
            )

    async def _retrieve_from_adls(self, query: GeospatialQuery) -> GeospatialDataResult:
        """Retrieve data from ADLS storage."""
        # This is a simplified implementation
        files = await self.adls_connector.list_files('metadata', 'image_')
        
        metadata_items = []
        for file_path in files[:query.max_results]:
            try:
                metadata = await self.adls_connector.read_json_file('metadata', file_path)
                metadata_items.append(metadata)
            except Exception as e:
                self.logger.warning("Failed to read metadata file", 
                                  file=file_path, error=str(e))
        
        return GeospatialDataResult(
            query_id=query.query_id,
            data_type="metadata",
            features=metadata_items,
            metadata={'source': 'adls', 'file_count': len(files)},
            source="adls",
            timestamp=datetime.now(timezone.utc)
        )

    def _combine_results(self, results: List[GeospatialDataResult], 
                        query: GeospatialQuery) -> GeospatialDataResult:
        """Combine multiple data retrieval results."""
        all_features = []
        combined_metadata = {}
        
        for result in results:
            all_features.extend(result.features)
            combined_metadata[result.source] = result.metadata
        
        return GeospatialDataResult(
            query_id=query.query_id,
            data_type="combined",
            features=all_features[:query.max_results],
            metadata=combined_metadata,
            source="data_retrieval_agent",
            timestamp=datetime.now(timezone.utc)
        )

    def _generate_cache_key(self, query: GeospatialQuery) -> str:
        """Generate cache key for query."""
        query_str = json.dumps(query.dict(), sort_keys=True)
        return hashlib.md5(query_str.encode()).hexdigest()

    def _is_cache_valid(self, cached_result: GeospatialDataResult) -> bool:
        """Check if cached result is still valid."""
        age = datetime.now(timezone.utc) - cached_result.timestamp
        return age.total_seconds() < self.cache_ttl

    async def _search_spatial_index(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search spatial indexes."""
        index_name = params.get('index', 'geospatial')
        query_text = params.get('query', '')
        filters = params.get('filters')
        top = params.get('top', 50)
        
        return await self.search_connector.search(index_name, query_text, filters, top)

    async def _validate_data_quality(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data quality."""
        data = params.get('data')
        if not data:
            raise ValueError("No data provided for validation")
        
        metrics = await self.data_validator.validate_geojson(data)
        return metrics.dict()

    async def _health_check(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Perform health check of all components."""
        health_status = {
            'agent': 'data_retrieval',
            'status': 'healthy',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'components': {}
        }
        
        # Check all connectors
        try:
            health_status['components']['adls'] = await self.adls_connector.health_check()
        except Exception as e:
            health_status['components']['adls'] = {'status': 'unhealthy', 'error': str(e)}
        
        try:
            health_status['components']['search'] = await self.search_connector.health_check()
        except Exception as e:
            health_status['components']['search'] = {'status': 'unhealthy', 'error': str(e)}
        
        # Check overall status
        component_statuses = [comp.get('status') for comp in health_status['components'].values()]
        if any(status == 'unhealthy' for status in component_statuses):
            health_status['status'] = 'degraded'
        
        return health_status