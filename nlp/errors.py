class BacktestPipelineError(Exception):
    """Base exception for NLP -> DSL -> backtest pipeline."""

    error_code = "PIPELINE_ERROR"

    def __init__(self, message: str, details=None):
        super().__init__(message)
        self.details = details or {}


class ParseError(BacktestPipelineError):
    error_code = "PARSE_ERROR"


class DSLValidationError(BacktestPipelineError):
    error_code = "DSL_VALIDATION_ERROR"


class CompileError(BacktestPipelineError):
    error_code = "COMPILE_ERROR"


class BacktestExecutionError(BacktestPipelineError):
    error_code = "BACKTEST_ERROR"

