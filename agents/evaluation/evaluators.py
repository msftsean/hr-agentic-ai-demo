"""
Evaluation Agent

This module implements the evaluation agent responsible for continuous
quality assessment, performance monitoring, and consistency validation
of the multi-agent system.
"""

from typing import Any, Dict, List, Optional, Union, Tuple
from datetime import datetime, timezone, timedelta
from enum import Enum
import asyncio
import statistics
import hashlib
import json
import uuid

import structlog
import numpy as np
from pydantic import BaseModel, Field
from shapely.geometry import Point, Polygon, shape
from shapely.ops import transform
import pyproj

logger = structlog.get_logger(__name__)


class EvaluationCategory(str, Enum):
    """Categories of evaluations."""
    ACCURACY = "accuracy"
    LATENCY = "latency"
    CONSISTENCY = "consistency"
    QUALITY = "quality"


class EvaluationResult(BaseModel):
    """Result of an evaluation."""
    evaluation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    category: EvaluationCategory
    metric_name: str
    score: float
    threshold: float
    passed: bool
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    execution_time_ms: float


class EvaluationSuite(BaseModel):
    """Collection of evaluation results."""
    suite_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    target_component: str
    evaluations: List[EvaluationResult]
    overall_score: float
    passed: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AccuracyEvaluator:
    """Evaluates the accuracy of geospatial responses."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="accuracy_evaluator")
        
        # Load ground truth data if available
        self.ground_truth = {}
        self._load_ground_truth()

    def _load_ground_truth(self) -> None:
        """Load ground truth data for evaluation."""
        # In a real implementation, this would load from a database or files
        self.ground_truth = {
            'spatial_accuracy': {
                'coordinate_precision': 0.0001,  # degrees
                'area_calculation_tolerance': 0.05,  # 5% tolerance
                'distance_calculation_tolerance': 0.02  # 2% tolerance
            },
            'feature_classification': {
                'expected_categories': ['urban', 'rural', 'water', 'forest', 'agriculture'],
                'classification_confidence_threshold': 0.8
            }
        }

    async def evaluate_spatial_accuracy(self, response_data: Dict[str, Any],
                                      expected_data: Optional[Dict[str, Any]] = None) -> EvaluationResult:
        """
        Evaluate the spatial accuracy of geospatial data.
        
        Args:
            response_data: The geospatial response to evaluate
            expected_data: Expected/ground truth data for comparison
            
        Returns:
            EvaluationResult with spatial accuracy metrics
        """
        start_time = datetime.now()
        
        try:
            features = response_data.get('features', [])
            if not features:
                return EvaluationResult(
                    category=EvaluationCategory.ACCURACY,
                    metric_name="spatial_accuracy",
                    score=0.0,
                    threshold=0.8,
                    passed=False,
                    details={'error': 'No features to evaluate'},
                    execution_time_ms=self._calculate_execution_time(start_time)
                )

            accuracy_scores = []
            details = {
                'feature_count': len(features),
                'evaluations': []
            }

            for i, feature in enumerate(features):
                feature_score = await self._evaluate_feature_accuracy(feature, expected_data)
                accuracy_scores.append(feature_score['score'])
                details['evaluations'].append({
                    'feature_index': i,
                    'score': feature_score['score'],
                    'issues': feature_score.get('issues', [])
                })

            overall_score = statistics.mean(accuracy_scores) if accuracy_scores else 0.0
            threshold = self.config.get('spatial_accuracy_threshold', 0.8)
            
            result = EvaluationResult(
                category=EvaluationCategory.ACCURACY,
                metric_name="spatial_accuracy",
                score=overall_score,
                threshold=threshold,
                passed=overall_score >= threshold,
                details=details,
                execution_time_ms=self._calculate_execution_time(start_time)
            )

            self.logger.info("Spatial accuracy evaluation completed",
                           score=overall_score,
                           threshold=threshold,
                           passed=result.passed)

            return result

        except Exception as e:
            self.logger.error("Spatial accuracy evaluation failed", error=str(e))
            return EvaluationResult(
                category=EvaluationCategory.ACCURACY,
                metric_name="spatial_accuracy",
                score=0.0,
                threshold=0.8,
                passed=False,
                details={'error': str(e)},
                execution_time_ms=self._calculate_execution_time(start_time)
            )

    async def _evaluate_feature_accuracy(self, feature: Dict[str, Any],
                                       expected_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Evaluate accuracy of a single feature."""
        issues = []
        score_components = []

        # Check geometry validity
        geometry = feature.get('geometry')
        if not geometry:
            issues.append("Missing geometry")
            return {'score': 0.0, 'issues': issues}

        try:
            shape_obj = shape(geometry)
            if not shape_obj.is_valid:
                issues.append("Invalid geometry")
                score_components.append(0.0)
            else:
                score_components.append(1.0)
        except Exception as e:
            issues.append(f"Geometry parsing error: {str(e)}")
            score_components.append(0.0)

        # Check coordinate precision
        coordinates = self._extract_coordinates(geometry)
        if coordinates:
            precision_score = self._evaluate_coordinate_precision(coordinates)
            score_components.append(precision_score)
        else:
            issues.append("No coordinates found")
            score_components.append(0.0)

        # Check attribute completeness
        properties = feature.get('properties', {})
        if properties:
            completeness_score = self._evaluate_attribute_completeness(properties)
            score_components.append(completeness_score)
        else:
            issues.append("Missing properties")
            score_components.append(0.5)  # Partial score for minimal feature

        overall_score = statistics.mean(score_components) if score_components else 0.0
        
        return {
            'score': overall_score,
            'issues': issues,
            'components': score_components
        }

    def _extract_coordinates(self, geometry: Dict[str, Any]) -> List[Tuple[float, float]]:
        """Extract coordinate pairs from geometry."""
        geom_type = geometry.get('type')
        coordinates = geometry.get('coordinates', [])
        
        if geom_type == 'Point':
            return [tuple(coordinates)]
        elif geom_type == 'LineString':
            return [tuple(coord) for coord in coordinates]
        elif geom_type == 'Polygon':
            # Return exterior ring coordinates
            return [tuple(coord) for coord in coordinates[0]] if coordinates else []
        elif geom_type == 'MultiPoint':
            return [tuple(coord) for coord in coordinates]
        elif geom_type == 'MultiLineString':
            all_coords = []
            for line in coordinates:
                all_coords.extend([tuple(coord) for coord in line])
            return all_coords
        elif geom_type == 'MultiPolygon':
            all_coords = []
            for polygon in coordinates:
                all_coords.extend([tuple(coord) for coord in polygon[0]])
            return all_coords
        
        return []

    def _evaluate_coordinate_precision(self, coordinates: List[Tuple[float, float]]) -> float:
        """Evaluate coordinate precision against standards."""
        precision_threshold = self.ground_truth['spatial_accuracy']['coordinate_precision']
        
        valid_coords = 0
        total_coords = len(coordinates)
        
        for lon, lat in coordinates:
            # Check if coordinates are within reasonable bounds
            if -180 <= lon <= 180 and -90 <= lat <= 90:
                # Check precision (simplified - counts decimal places)
                lon_precision = len(str(lon).split('.')[-1]) if '.' in str(lon) else 0
                lat_precision = len(str(lat).split('.')[-1]) if '.' in str(lat) else 0
                
                if lon_precision >= 4 and lat_precision >= 4:  # At least 4 decimal places
                    valid_coords += 1
        
        return valid_coords / total_coords if total_coords > 0 else 0.0

    def _evaluate_attribute_completeness(self, properties: Dict[str, Any]) -> float:
        """Evaluate completeness of feature attributes."""
        if not properties:
            return 0.0
        
        # Check for required attributes (simplified)
        required_attrs = ['name', 'type', 'id']
        present_attrs = sum(1 for attr in required_attrs if attr in properties)
        
        # Check for null/empty values
        non_empty_values = sum(1 for value in properties.values() 
                              if value is not None and str(value).strip())
        
        completeness_score = (present_attrs / len(required_attrs)) * 0.6 + \
                           (non_empty_values / len(properties)) * 0.4
        
        return min(completeness_score, 1.0)

    def _calculate_execution_time(self, start_time: datetime) -> float:
        """Calculate execution time in milliseconds."""
        return (datetime.now() - start_time).total_seconds() * 1000


class LatencyEvaluator:
    """Evaluates system performance and latency metrics."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="latency_evaluator")
        
        # Performance thresholds
        self.thresholds = {
            'response_time_ms': config.get('max_response_time_ms', 2000),
            'data_retrieval_ms': config.get('max_data_retrieval_ms', 1000),
            'processing_time_ms': config.get('max_processing_time_ms', 500),
            'cache_hit_ratio': config.get('min_cache_hit_ratio', 0.7)
        }

    async def evaluate_response_time(self, operation_metrics: Dict[str, Any]) -> EvaluationResult:
        """Evaluate response time performance."""
        start_time = datetime.now()
        
        total_time = operation_metrics.get('total_time_ms', 0)
        threshold = self.thresholds['response_time_ms']
        
        # Calculate performance score (inverse relationship with time)
        if total_time == 0:
            score = 0.0
        elif total_time <= threshold:
            score = 1.0
        else:
            # Exponential decay for times over threshold
            score = max(0.0, np.exp(-(total_time - threshold) / threshold))
        
        details = {
            'total_time_ms': total_time,
            'breakdown': operation_metrics.get('breakdown', {}),
            'threshold_ms': threshold
        }
        
        result = EvaluationResult(
            category=EvaluationCategory.LATENCY,
            metric_name="response_time",
            score=score,
            threshold=threshold,
            passed=total_time <= threshold,
            details=details,
            execution_time_ms=self._calculate_execution_time(start_time)
        )
        
        self.logger.info("Response time evaluation completed",
                        total_time_ms=total_time,
                        score=score,
                        passed=result.passed)
        
        return result

    async def evaluate_throughput(self, throughput_data: Dict[str, Any]) -> EvaluationResult:
        """Evaluate system throughput metrics."""
        start_time = datetime.now()
        
        requests_per_second = throughput_data.get('requests_per_second', 0)
        concurrent_users = throughput_data.get('concurrent_users', 1)
        
        # Calculate throughput score based on requests per second per user
        throughput_per_user = requests_per_second / concurrent_users if concurrent_users > 0 else 0
        
        # Expected baseline: 1 request per second per user
        baseline_throughput = 1.0
        score = min(1.0, throughput_per_user / baseline_throughput)
        
        details = {
            'requests_per_second': requests_per_second,
            'concurrent_users': concurrent_users,
            'throughput_per_user': throughput_per_user,
            'baseline_throughput': baseline_throughput
        }
        
        result = EvaluationResult(
            category=EvaluationCategory.LATENCY,
            metric_name="throughput",
            score=score,
            threshold=baseline_throughput,
            passed=throughput_per_user >= baseline_throughput,
            details=details,
            execution_time_ms=self._calculate_execution_time(start_time)
        )
        
        self.logger.info("Throughput evaluation completed",
                        throughput_per_user=throughput_per_user,
                        score=score,
                        passed=result.passed)
        
        return result

    async def evaluate_cache_performance(self, cache_metrics: Dict[str, Any]) -> EvaluationResult:
        """Evaluate cache hit ratio and performance."""
        start_time = datetime.now()
        
        cache_hits = cache_metrics.get('cache_hits', 0)
        cache_misses = cache_metrics.get('cache_misses', 0)
        total_requests = cache_hits + cache_misses
        
        hit_ratio = cache_hits / total_requests if total_requests > 0 else 0.0
        threshold = self.thresholds['cache_hit_ratio']
        
        score = hit_ratio / threshold if threshold > 0 else 0.0
        score = min(1.0, score)
        
        details = {
            'cache_hits': cache_hits,
            'cache_misses': cache_misses,
            'total_requests': total_requests,
            'hit_ratio': hit_ratio,
            'threshold': threshold
        }
        
        result = EvaluationResult(
            category=EvaluationCategory.LATENCY,
            metric_name="cache_performance",
            score=score,
            threshold=threshold,
            passed=hit_ratio >= threshold,
            details=details,
            execution_time_ms=self._calculate_execution_time(start_time)
        )
        
        self.logger.info("Cache performance evaluation completed",
                        hit_ratio=hit_ratio,
                        score=score,
                        passed=result.passed)
        
        return result

    def _calculate_execution_time(self, start_time: datetime) -> float:
        """Calculate execution time in milliseconds."""
        return (datetime.now() - start_time).total_seconds() * 1000


class ConsistencyEvaluator:
    """Evaluates consistency of responses across different queries and time."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="consistency_evaluator")
        
        # Store recent responses for consistency checking
        self.response_history = {}
        self.max_history_size = config.get('max_history_size', 1000)

    async def evaluate_response_consistency(self, current_response: Dict[str, Any],
                                         query_signature: str) -> EvaluationResult:
        """Evaluate consistency of current response with historical responses."""
        start_time = datetime.now()
        
        # Check if we have historical data for this query type
        if query_signature not in self.response_history:
            # First time seeing this query, store and return perfect score
            self._store_response(query_signature, current_response)
            
            result = EvaluationResult(
                category=EvaluationCategory.CONSISTENCY,
                metric_name="response_consistency",
                score=1.0,
                threshold=0.9,
                passed=True,
                details={'status': 'baseline_established', 'query_signature': query_signature},
                execution_time_ms=self._calculate_execution_time(start_time)
            )
            
            return result

        # Compare with historical responses
        historical_responses = self.response_history[query_signature]
        consistency_scores = []
        
        for historical_response in historical_responses[-5:]:  # Compare with last 5 responses
            similarity_score = await self._calculate_response_similarity(
                current_response, historical_response['data']
            )
            consistency_scores.append(similarity_score)

        average_consistency = statistics.mean(consistency_scores) if consistency_scores else 0.0
        threshold = 0.9
        
        details = {
            'query_signature': query_signature,
            'historical_comparisons': len(consistency_scores),
            'individual_scores': consistency_scores,
            'average_consistency': average_consistency
        }
        
        # Store current response for future comparisons
        self._store_response(query_signature, current_response)
        
        result = EvaluationResult(
            category=EvaluationCategory.CONSISTENCY,
            metric_name="response_consistency",
            score=average_consistency,
            threshold=threshold,
            passed=average_consistency >= threshold,
            details=details,
            execution_time_ms=self._calculate_execution_time(start_time)
        )
        
        self.logger.info("Response consistency evaluation completed",
                        query_signature=query_signature,
                        consistency_score=average_consistency,
                        passed=result.passed)
        
        return result

    async def _calculate_response_similarity(self, response1: Dict[str, Any],
                                           response2: Dict[str, Any]) -> float:
        """Calculate similarity between two responses."""
        # Extract comparable features
        features1 = response1.get('features', [])
        features2 = response2.get('features', [])
        
        if not features1 and not features2:
            return 1.0  # Both empty
        
        if not features1 or not features2:
            return 0.0  # One empty, one not
        
        # Compare feature counts
        count_similarity = min(len(features1), len(features2)) / max(len(features1), len(features2))
        
        # Compare feature types and properties (simplified)
        type_matches = 0
        property_matches = 0
        total_comparisons = min(len(features1), len(features2))
        
        for i in range(total_comparisons):
            f1 = features1[i]
            f2 = features2[i]
            
            # Compare geometry types
            if f1.get('geometry', {}).get('type') == f2.get('geometry', {}).get('type'):
                type_matches += 1
            
            # Compare properties (simplified)
            props1 = f1.get('properties', {})
            props2 = f2.get('properties', {})
            
            if props1 and props2:
                common_keys = set(props1.keys()) & set(props2.keys())
                if common_keys:
                    matching_values = sum(1 for key in common_keys 
                                        if props1[key] == props2[key])
                    property_matches += matching_values / len(common_keys)
        
        type_similarity = type_matches / total_comparisons if total_comparisons > 0 else 0.0
        property_similarity = property_matches / total_comparisons if total_comparisons > 0 else 0.0
        
        # Weighted average of different similarity aspects
        overall_similarity = (count_similarity * 0.3 + 
                            type_similarity * 0.4 + 
                            property_similarity * 0.3)
        
        return overall_similarity

    def _store_response(self, query_signature: str, response: Dict[str, Any]) -> None:
        """Store response for future consistency checks."""
        if query_signature not in self.response_history:
            self.response_history[query_signature] = []
        
        history = self.response_history[query_signature]
        history.append({
            'timestamp': datetime.now(timezone.utc),
            'data': response.copy()
        })
        
        # Maintain history size limit
        if len(history) > self.max_history_size:
            history.pop(0)

    def _generate_query_signature(self, query: Dict[str, Any]) -> str:
        """Generate a signature for query type classification."""
        # Simplified signature generation
        query_type = query.get('type', 'unknown')
        spatial_filter = query.get('spatial_filter', {})
        filter_type = spatial_filter.get('type', 'none')
        
        signature_data = {
            'query_type': query_type,
            'filter_type': filter_type,
            'data_sources': sorted(query.get('data_sources', []))
        }
        
        signature_str = json.dumps(signature_data, sort_keys=True)
        return hashlib.md5(signature_str.encode()).hexdigest()

    def _calculate_execution_time(self, start_time: datetime) -> float:
        """Calculate execution time in milliseconds."""
        return (datetime.now() - start_time).total_seconds() * 1000


class EvaluationAgent:
    """Main Evaluation Agent coordinating all evaluation activities."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="evaluation_agent")
        
        # Initialize evaluators
        self.accuracy_evaluator = AccuracyEvaluator(config)
        self.latency_evaluator = LatencyEvaluator(config)
        self.consistency_evaluator = ConsistencyEvaluator(config)
        
        # Evaluation history
        self.evaluation_history = []
        self.max_history_size = config.get('max_evaluation_history', 10000)

    async def execute_action(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an evaluation action."""
        self.logger.info("Executing evaluation action", action=action)
        
        action_map = {
            'evaluate_response_quality': self._evaluate_response_quality,
            'evaluate_system_performance': self._evaluate_system_performance,
            'evaluate_consistency': self._evaluate_consistency,
            'generate_evaluation_report': self._generate_evaluation_report,
            'health_check': self._health_check
        }
        
        if action not in action_map:
            raise ValueError(f"Unknown action: {action}")
        
        return await action_map[action](parameters)

    async def _evaluate_response_quality(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the quality of a response."""
        response_data = params.get('response_data')
        expected_data = params.get('expected_data')
        
        if not response_data:
            raise ValueError("No response data provided for evaluation")
        
        # Run multiple evaluations
        evaluations = []
        
        # Spatial accuracy evaluation
        accuracy_result = await self.accuracy_evaluator.evaluate_spatial_accuracy(
            response_data, expected_data
        )
        evaluations.append(accuracy_result)
        
        # Create evaluation suite
        suite = EvaluationSuite(
            target_component="response_quality",
            evaluations=evaluations,
            overall_score=statistics.mean([eval.score for eval in evaluations]),
            passed=all(eval.passed for eval in evaluations)
        )
        
        # Store in history
        self._store_evaluation_suite(suite)
        
        return suite.dict()

    async def _evaluate_system_performance(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate system performance metrics."""
        operation_metrics = params.get('operation_metrics', {})
        throughput_data = params.get('throughput_data', {})
        cache_metrics = params.get('cache_metrics', {})
        
        evaluations = []
        
        # Response time evaluation
        if operation_metrics:
            response_time_result = await self.latency_evaluator.evaluate_response_time(
                operation_metrics
            )
            evaluations.append(response_time_result)
        
        # Throughput evaluation
        if throughput_data:
            throughput_result = await self.latency_evaluator.evaluate_throughput(
                throughput_data
            )
            evaluations.append(throughput_result)
        
        # Cache performance evaluation
        if cache_metrics:
            cache_result = await self.latency_evaluator.evaluate_cache_performance(
                cache_metrics
            )
            evaluations.append(cache_result)
        
        if not evaluations:
            raise ValueError("No performance metrics provided for evaluation")
        
        suite = EvaluationSuite(
            target_component="system_performance",
            evaluations=evaluations,
            overall_score=statistics.mean([eval.score for eval in evaluations]),
            passed=all(eval.passed for eval in evaluations)
        )
        
        self._store_evaluation_suite(suite)
        
        return suite.dict()

    async def _evaluate_consistency(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate response consistency."""
        current_response = params.get('current_response')
        query_signature = params.get('query_signature')
        
        if not current_response or not query_signature:
            raise ValueError("Both current_response and query_signature required")
        
        consistency_result = await self.consistency_evaluator.evaluate_response_consistency(
            current_response, query_signature
        )
        
        suite = EvaluationSuite(
            target_component="response_consistency",
            evaluations=[consistency_result],
            overall_score=consistency_result.score,
            passed=consistency_result.passed
        )
        
        self._store_evaluation_suite(suite)
        
        return suite.dict()

    async def _generate_evaluation_report(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive evaluation report."""
        time_range_hours = params.get('time_range_hours', 24)
        target_component = params.get('target_component')
        
        # Filter evaluations by time range
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=time_range_hours)
        recent_evaluations = [
            suite for suite in self.evaluation_history
            if suite.timestamp >= cutoff_time
        ]
        
        if target_component:
            recent_evaluations = [
                suite for suite in recent_evaluations
                if suite.target_component == target_component
            ]
        
        if not recent_evaluations:
            return {
                'report_id': str(uuid.uuid4()),
                'time_range_hours': time_range_hours,
                'target_component': target_component,
                'message': 'No evaluations found for the specified criteria',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
        
        # Calculate summary statistics
        all_scores = [suite.overall_score for suite in recent_evaluations]
        pass_rate = sum(1 for suite in recent_evaluations if suite.passed) / len(recent_evaluations)
        
        # Group by category
        category_stats = {}
        for suite in recent_evaluations:
            for evaluation in suite.evaluations:
                category = evaluation.category
                if category not in category_stats:
                    category_stats[category] = []
                category_stats[category].append(evaluation.score)
        
        category_summary = {}
        for category, scores in category_stats.items():
            category_summary[category] = {
                'count': len(scores),
                'average_score': statistics.mean(scores),
                'min_score': min(scores),
                'max_score': max(scores),
                'std_dev': statistics.stdev(scores) if len(scores) > 1 else 0.0
            }
        
        report = {
            'report_id': str(uuid.uuid4()),
            'time_range_hours': time_range_hours,
            'target_component': target_component,
            'summary': {
                'total_evaluations': len(recent_evaluations),
                'overall_pass_rate': pass_rate,
                'average_score': statistics.mean(all_scores),
                'min_score': min(all_scores),
                'max_score': max(all_scores)
            },
            'category_breakdown': category_summary,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.info("Evaluation report generated",
                        total_evaluations=len(recent_evaluations),
                        pass_rate=pass_rate,
                        average_score=statistics.mean(all_scores))
        
        return report

    def _store_evaluation_suite(self, suite: EvaluationSuite) -> None:
        """Store evaluation suite in history."""
        self.evaluation_history.append(suite)
        
        # Maintain history size limit
        if len(self.evaluation_history) > self.max_history_size:
            self.evaluation_history.pop(0)

    async def _health_check(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Perform health check of evaluation components."""
        health_status = {
            'agent': 'evaluation',
            'status': 'healthy',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'components': {
                'accuracy_evaluator': {'status': 'healthy'},
                'latency_evaluator': {'status': 'healthy'},
                'consistency_evaluator': {'status': 'healthy'}
            },
            'metrics': {
                'evaluation_history_size': len(self.evaluation_history),
                'consistency_history_size': len(self.consistency_evaluator.response_history)
            }
        }
        
        return health_status