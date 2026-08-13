from typing import Dict, Any, List
from pydantic import BaseModel, Field

class MetricScore(BaseModel):
    precision: float
    recall: float
    f1: float
    accuracy: float
    tp: int
    fp: int
    fn: int
    tn: int

def calculate_metrics(tp: int, fp: int, fn: int, tn: int) -> MetricScore:
    """Compute precision, recall, F1, and accuracy from confusion matrix."""
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    total = tp + tn + fp + fn
    accuracy = (tp + tn) / total if total > 0 else 0.0

    return MetricScore(
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        accuracy=round(accuracy, 4),
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn
    )

def format_markdown_table(headers: List[str], rows: List[List[Any]]) -> str:
    """Helper to generate clean Markdown tables."""
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)
