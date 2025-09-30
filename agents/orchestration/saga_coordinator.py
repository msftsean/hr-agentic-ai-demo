"""
Orchestration Agent - Saga Pattern Implementation

This module implements the orchestration agent responsible for managing
multi-step workflows across different agents using the Saga pattern for
deterministic, recoverable operations.
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timezone
from enum import Enum
import asyncio
import uuid
import structlog

from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)


class WorkflowStatus(str, Enum):
    """Workflow execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"


class StepStatus(str, Enum):
    """Individual step status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATED = "compensated"


class WorkflowStep(BaseModel):
    """Represents a single step in a workflow."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    agent_type: str
    action: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    compensation_action: Optional[str] = None
    compensation_parameters: Dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = 30
    retry_count: int = 0
    max_retries: int = 3
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


class WorkflowDefinition(BaseModel):
    """Defines a complete workflow with all its steps."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    steps: List[WorkflowStep]
    parallel_execution: bool = False
    timeout_seconds: int = 300
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkflowExecution(BaseModel):
    """Tracks the execution state of a workflow."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workflow_definition_id: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    step_results: Dict[str, Any] = Field(default_factory=dict)
    compensation_log: List[Dict[str, Any]] = Field(default_factory=list)


class SagaCoordinator:
    """
    Saga Coordinator implements the Saga pattern for distributed transaction management.
    
    It ensures that either all steps in a workflow complete successfully, or
    compensating actions are executed to maintain consistency.
    """

    def __init__(self, state_manager: 'StateManager', agent_registry: 'AgentRegistry'):
        self.state_manager = state_manager
        self.agent_registry = agent_registry
        self.logger = logger.bind(component="saga_coordinator")

    async def execute_workflow(self, workflow_def: WorkflowDefinition) -> WorkflowExecution:
        """
        Execute a workflow using the Saga pattern.
        
        Args:
            workflow_def: The workflow definition to execute
            
        Returns:
            WorkflowExecution: The execution result with status and results
        """
        execution = WorkflowExecution(
            workflow_definition_id=workflow_def.id,
            started_at=datetime.now(timezone.utc)
        )
        
        self.logger.info("Starting workflow execution", 
                        workflow_id=workflow_def.id, 
                        execution_id=execution.id)
        
        try:
            # Update execution status to running
            execution.status = WorkflowStatus.RUNNING
            await self.state_manager.save_execution_state(execution)
            
            if workflow_def.parallel_execution:
                await self._execute_parallel_steps(workflow_def, execution)
            else:
                await self._execute_sequential_steps(workflow_def, execution)
            
            # Mark workflow as completed
            execution.status = WorkflowStatus.COMPLETED
            execution.completed_at = datetime.now(timezone.utc)
            
            self.logger.info("Workflow execution completed successfully",
                           workflow_id=workflow_def.id,
                           execution_id=execution.id)
            
        except Exception as e:
            self.logger.error("Workflow execution failed",
                            workflow_id=workflow_def.id,
                            execution_id=execution.id,
                            error=str(e))
            
            execution.status = WorkflowStatus.FAILED
            execution.error_message = str(e)
            execution.completed_at = datetime.now(timezone.utc)
            
            # Execute compensation logic
            await self._compensate_workflow(workflow_def, execution)
        
        finally:
            await self.state_manager.save_execution_state(execution)
        
        return execution

    async def _execute_sequential_steps(self, workflow_def: WorkflowDefinition, 
                                      execution: WorkflowExecution) -> None:
        """Execute workflow steps sequentially."""
        for step in workflow_def.steps:
            try:
                result = await self._execute_step(step, execution.context)
                execution.step_results[step.id] = result
                execution.context.update(result.get('context_updates', {}))
                
                step.status = StepStatus.COMPLETED
                step.completed_at = datetime.now(timezone.utc)
                step.result = result
                
            except Exception as e:
                step.status = StepStatus.FAILED
                step.error_message = str(e)
                step.completed_at = datetime.now(timezone.utc)
                raise

    async def _execute_parallel_steps(self, workflow_def: WorkflowDefinition,
                                     execution: WorkflowExecution) -> None:
        """Execute workflow steps in parallel."""
        tasks = []
        for step in workflow_def.steps:
            task = asyncio.create_task(self._execute_step_with_context(step, execution))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(results):
            step = workflow_def.steps[i]
            if isinstance(result, Exception):
                step.status = StepStatus.FAILED
                step.error_message = str(result)
                raise result
            else:
                execution.step_results[step.id] = result
                step.status = StepStatus.COMPLETED
                step.result = result

    async def _execute_step_with_context(self, step: WorkflowStep, 
                                       execution: WorkflowExecution) -> Dict[str, Any]:
        """Execute a single step with shared context."""
        return await self._execute_step(step, execution.context)

    async def _execute_step(self, step: WorkflowStep, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a single workflow step.
        
        Args:
            step: The step to execute
            context: Shared workflow context
            
        Returns:
            Dict containing the step execution result
        """
        step.started_at = datetime.now(timezone.utc)
        step.status = StepStatus.RUNNING
        
        self.logger.info("Executing workflow step",
                        step_id=step.id,
                        step_name=step.name,
                        agent_type=step.agent_type)
        
        agent = await self.agent_registry.get_agent(step.agent_type)
        
        # Merge step parameters with context
        execution_params = {**step.parameters, **context}
        
        # Execute the step with retry logic
        for attempt in range(step.max_retries + 1):
            try:
                result = await asyncio.wait_for(
                    agent.execute_action(step.action, execution_params),
                    timeout=step.timeout_seconds
                )
                
                step.retry_count = attempt
                return result
                
            except asyncio.TimeoutError:
                error_msg = f"Step timed out after {step.timeout_seconds} seconds"
                self.logger.warning("Step execution timeout",
                                  step_id=step.id,
                                  attempt=attempt + 1)
                if attempt == step.max_retries:
                    raise Exception(error_msg)
                    
            except Exception as e:
                self.logger.warning("Step execution failed",
                                  step_id=step.id,
                                  attempt=attempt + 1,
                                  error=str(e))
                if attempt == step.max_retries:
                    raise
                
                # Wait before retry with exponential backoff
                await asyncio.sleep(2 ** attempt)

    async def _compensate_workflow(self, workflow_def: WorkflowDefinition,
                                 execution: WorkflowExecution) -> None:
        """
        Execute compensation actions for failed workflow.
        
        Compensation is executed in reverse order of the original steps.
        """
        execution.status = WorkflowStatus.COMPENSATING
        await self.state_manager.save_execution_state(execution)
        
        self.logger.info("Starting workflow compensation",
                        workflow_id=workflow_def.id,
                        execution_id=execution.id)
        
        # Execute compensation in reverse order
        completed_steps = [step for step in workflow_def.steps 
                          if step.status == StepStatus.COMPLETED]
        
        for step in reversed(completed_steps):
            if step.compensation_action:
                try:
                    await self._execute_compensation(step, execution)
                    step.status = StepStatus.COMPENSATED
                    
                except Exception as e:
                    self.logger.error("Compensation failed",
                                    step_id=step.id,
                                    error=str(e))
                    # Continue with other compensations even if one fails
        
        execution.status = WorkflowStatus.COMPENSATED
        self.logger.info("Workflow compensation completed",
                        workflow_id=workflow_def.id,
                        execution_id=execution.id)

    async def _execute_compensation(self, step: WorkflowStep, 
                                  execution: WorkflowExecution) -> None:
        """Execute compensation action for a specific step."""
        self.logger.info("Executing compensation",
                        step_id=step.id,
                        compensation_action=step.compensation_action)
        
        agent = await self.agent_registry.get_agent(step.agent_type)
        
        compensation_params = {
            **step.compensation_parameters,
            'original_result': step.result,
            'execution_context': execution.context
        }
        
        result = await agent.execute_action(step.compensation_action, compensation_params)
        
        execution.compensation_log.append({
            'step_id': step.id,
            'compensation_action': step.compensation_action,
            'result': result,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })


class StateManager:
    """Manages the persistent state of workflow executions."""
    
    def __init__(self, database_connection):
        self.db = database_connection
        self.logger = logger.bind(component="state_manager")

    async def save_execution_state(self, execution: WorkflowExecution) -> None:
        """Save workflow execution state to persistent storage."""
        # Implementation would save to database
        self.logger.debug("Saving execution state", execution_id=execution.id)

    async def load_execution_state(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Load workflow execution state from persistent storage."""
        # Implementation would load from database
        self.logger.debug("Loading execution state", execution_id=execution_id)
        return None

    async def get_execution_history(self, workflow_id: str) -> List[WorkflowExecution]:
        """Get execution history for a workflow."""
        # Implementation would query database
        return []


class AgentRegistry:
    """Registry for managing available agents."""
    
    def __init__(self):
        self.agents = {}
        self.logger = logger.bind(component="agent_registry")

    def register_agent(self, agent_type: str, agent_instance) -> None:
        """Register an agent instance."""
        self.agents[agent_type] = agent_instance
        self.logger.info("Agent registered", agent_type=agent_type)

    async def get_agent(self, agent_type: str):
        """Get an agent instance by type."""
        if agent_type not in self.agents:
            raise ValueError(f"Agent type '{agent_type}' not registered")
        return self.agents[agent_type]

    def list_agents(self) -> List[str]:
        """List all registered agent types."""
        return list(self.agents.keys())