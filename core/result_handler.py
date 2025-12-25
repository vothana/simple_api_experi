"""Result handler for exporting test results."""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from enum import Enum

from models.result import TestResult


class ExportFormat(Enum):
    """Export format options."""

    PREVIEW = "preview"  # Show in GUI only
    SEPARATE = "separate"  # Per-user files
    MERGED = "merged"  # Single file


class ResultHandler:
    """Handle test result export and formatting."""

    def __init__(self, results_dir: str = "results"):
        """Initialize result handler."""
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def format_result(self, result: TestResult) -> Dict[str, Any]:
        """Format result for export."""
        return result.to_dict()

    def export_separate(
        self,
        results: List[TestResult],
        base_path: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Export results as separate files per user.

        Returns:
            Dictionary mapping user_id to file path
        """
        if base_path:
            export_dir = Path(base_path)
        else:
            export_dir = self.results_dir
        export_dir.mkdir(parents=True, exist_ok=True)

        file_paths = {}
        user_results: Dict[str, List[TestResult]] = {}

        # Group results by user
        for result in results:
            if result.user_id not in user_results:
                user_results[result.user_id] = []
            user_results[result.user_id].append(result)

        # Export per user
        for user_id, user_result_list in user_results.items():
            user_dir = export_dir / f"user_{user_id}"
            user_dir.mkdir(parents=True, exist_ok=True)

            # Format results
            formatted_results = [self.format_result(r) for r in user_result_list]

            # Save to file
            file_path = user_dir / "response.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(formatted_results, f, indent=2, ensure_ascii=False)

            file_paths[user_id] = str(file_path)

        return file_paths

    def export_merged(
        self,
        results: List[TestResult],
        file_path: Optional[str] = None,
    ) -> str:
        """
        Export all results to a single JSON file.

        Returns:
            Path to exported file
        """
        if file_path:
            export_path = Path(file_path)
        else:
            export_path = self.results_dir / "all_results.json"

        export_path.parent.mkdir(parents=True, exist_ok=True)

        # Format all results
        formatted_results = [self.format_result(r) for r in results]

        # Save to file
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(formatted_results, f, indent=2, ensure_ascii=False)

        return str(export_path)

    def export(
        self,
        results: List[TestResult],
        format_type: ExportFormat,
        file_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Export results based on format type.

        Returns:
            Dictionary with export information
        """
        if format_type == ExportFormat.PREVIEW:
            # Just return formatted results for preview
            return {
                "format": "preview",
                "count": len(results),
                "results": [self.format_result(r) for r in results],
            }
        elif format_type == ExportFormat.SEPARATE:
            file_paths = self.export_separate(results, file_path)
            return {
                "format": "separate",
                "count": len(results),
                "file_paths": file_paths,
            }
        elif format_type == ExportFormat.MERGED:
            export_path = self.export_merged(results, file_path)
            return {
                "format": "merged",
                "count": len(results),
                "file_path": export_path,
            }
        else:
            raise ValueError(f"Unknown export format: {format_type}")

    def load_results(self, file_path: str) -> List[TestResult]:
        """Load results from JSON file."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        results = []
        if isinstance(data, list):
            for item in data:
                results.append(TestResult.from_dict(item))
        elif isinstance(data, dict):
            results.append(TestResult.from_dict(data))

        return results

    def save_users(self, users: List[Dict[str, Any]], file_path: str):
        """Save user list to JSON file."""
        file_path_obj = Path(file_path)
        file_path_obj.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path_obj, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2, ensure_ascii=False)

    def load_users(self, file_path: str) -> List[Dict[str, Any]]:
        """Load user list from JSON file."""
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

