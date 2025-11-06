"""
Content Versioning and Lineage Tracking System
Manages evolution of content over time with full audit trail
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
import json
import difflib


@dataclass
class ContentVersion:
    """Track content evolution over time"""
    id: str                              # Content ID
    version: int                         # Version number
    content_hash: str                    # SHA-256 hash of content
    created_at: datetime                 # Creation timestamp
    created_by: str = "system"           # User or system that created
    parent_version: Optional[int] = None # Previous version
    changes: Dict = field(default_factory=dict)      # What changed
    metadata: Dict = field(default_factory=dict)     # Additional info
    status: str = "active"               # active, deprecated, draft

    def to_dict(self) -> Dict:
        """Convert to dictionary for storage"""
        return {
            'id': self.id,
            'version': self.version,
            'content_hash': self.content_hash,
            'created_at': self.created_at.isoformat(),
            'created_by': self.created_by,
            'parent_version': self.parent_version,
            'changes': self.changes,
            'metadata': self.metadata,
            'status': self.status
        }


class VersionManager:
    """
    Manage content versioning and lineage
    Tracks all changes to content over time
    """

    def __init__(self, db_connection=None):
        """
        Initialize version manager

        Args:
            db_connection: Database connection for persistence
        """
        self.db = db_connection
        self.version_cache = {}  # In-memory cache

    def create_version(self, content_id: str, content: Any,
                       changes: Optional[Dict] = None,
                       created_by: str = "system") -> ContentVersion:
        """
        Create a new version of content

        Args:
            content_id: ID of content (from IDGenerator)
            content: Actual content
            changes: Description of what changed
            created_by: User or system creating version

        Returns:
            ContentVersion object
        """
        from .id_generator import IDGenerator

        # Generate content hash
        if isinstance(content, str):
            content_hash = IDGenerator.generate_hash(content)
        elif isinstance(content, bytes):
            content_hash = IDGenerator.generate_hash(content)
        elif isinstance(content, dict):
            content_hash = IDGenerator.generate_hash(json.dumps(content, sort_keys=True))
        else:
            content_hash = IDGenerator.generate_hash(str(content))

        # Get current version number
        current_version = self._get_latest_version_number(content_id)
        new_version = current_version + 1 if current_version else 1

        # Create version object
        version = ContentVersion(
            id=content_id,
            version=new_version,
            content_hash=content_hash,
            created_at=datetime.utcnow(),
            created_by=created_by,
            parent_version=current_version,
            changes=changes or {},
            metadata={'source': 'ocr_pipeline', 'size': len(str(content))}
        )

        # Store in cache and DB
        self._store_version(version)

        return version

    def _get_latest_version_number(self, content_id: str) -> Optional[int]:
        """Get the latest version number for a content ID"""
        # Check cache first
        if content_id in self.version_cache:
            versions = self.version_cache[content_id]
            return max(v.version for v in versions) if versions else None

        # Check database if available
        if self.db:
            result = self.db.execute(
                "SELECT MAX(version) FROM content_versions WHERE id = %s",
                (content_id,)
            )
            return result.fetchone()[0] if result else None

        return None

    def _store_version(self, version: ContentVersion):
        """Store version in cache and database"""
        # Store in cache
        if version.id not in self.version_cache:
            self.version_cache[version.id] = []
        self.version_cache[version.id].append(version)

        # Store in database if available
        if self.db:
            self.db.execute("""
                INSERT INTO content_versions
                (id, version, content_hash, created_at, created_by,
                 parent_version, changes, metadata, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                version.id,
                version.version,
                version.content_hash,
                version.created_at,
                version.created_by,
                version.parent_version,
                json.dumps(version.changes),
                json.dumps(version.metadata),
                version.status
            ))

    def get_version_history(self, content_id: str) -> List[ContentVersion]:
        """
        Retrieve all versions of a content piece

        Args:
            content_id: Base content ID

        Returns:
            List of ContentVersion objects, newest first
        """
        # Check cache
        if content_id in self.version_cache:
            versions = self.version_cache[content_id]
            return sorted(versions, key=lambda v: v.version, reverse=True)

        # Check database
        if self.db:
            results = self.db.execute("""
                SELECT * FROM content_versions
                WHERE id = %s
                ORDER BY version DESC
            """, (content_id,))

            versions = []
            for row in results:
                version = ContentVersion(
                    id=row['id'],
                    version=row['version'],
                    content_hash=row['content_hash'],
                    created_at=row['created_at'],
                    created_by=row['created_by'],
                    parent_version=row['parent_version'],
                    changes=json.loads(row['changes']),
                    metadata=json.loads(row['metadata']),
                    status=row['status']
                )
                versions.append(version)

            return versions

        return []

    def get_version(self, content_id: str, version: int) -> Optional[ContentVersion]:
        """
        Get specific version of content

        Args:
            content_id: Content ID
            version: Version number

        Returns:
            ContentVersion or None if not found
        """
        history = self.get_version_history(content_id)
        for v in history:
            if v.version == version:
                return v
        return None

    def compare_versions(self, content_id: str, version1: int,
                         version2: int) -> Dict:
        """
        Compare two versions and return differences

        Args:
            content_id: Content ID
            version1: First version number
            version2: Second version number

        Returns:
            Dictionary with comparison results
        """
        v1 = self.get_version(content_id, version1)
        v2 = self.get_version(content_id, version2)

        if not v1 or not v2:
            raise ValueError(f"Version not found for {content_id}")

        comparison = {
            'content_id': content_id,
            'version1': version1,
            'version2': version2,
            'hash_changed': v1.content_hash != v2.content_hash,
            'version_delta': v2.version - v1.version,
            'time_delta': (v2.created_at - v1.created_at).total_seconds(),
            'v1_metadata': v1.metadata,
            'v2_metadata': v2.metadata,
            'v2_changes': v2.changes
        }

        return comparison

    def rollback_version(self, content_id: str, target_version: int,
                         reason: str) -> ContentVersion:
        """
        Rollback to a previous version

        Args:
            content_id: Content ID
            target_version: Version to rollback to
            reason: Reason for rollback

        Returns:
            New ContentVersion (rollback creates new version)
        """
        target = self.get_version(content_id, target_version)
        if not target:
            raise ValueError(f"Version {target_version} not found for {content_id}")

        # Create new version with old content
        new_version = self.create_version(
            content_id=content_id,
            content=target.content_hash,  # Would need actual content in production
            changes={
                'type': 'rollback',
                'target_version': target_version,
                'reason': reason
            },
            created_by='rollback_system'
        )

        return new_version

    def mark_deprecated(self, content_id: str, version: int,
                        reason: str) -> None:
        """
        Mark a version as deprecated

        Args:
            content_id: Content ID
            version: Version to deprecate
            reason: Reason for deprecation
        """
        v = self.get_version(content_id, version)
        if v:
            v.status = 'deprecated'
            v.metadata['deprecation_reason'] = reason
            v.metadata['deprecated_at'] = datetime.utcnow().isoformat()

            # Update in database
            if self.db:
                self.db.execute("""
                    UPDATE content_versions
                    SET status = 'deprecated', metadata = %s
                    WHERE id = %s AND version = %s
                """, (json.dumps(v.metadata), content_id, version))

    def get_lineage_tree(self, content_id: str) -> Dict:
        """
        Get complete lineage tree for content

        Args:
            content_id: Content ID

        Returns:
            Dictionary representing version tree
        """
        versions = self.get_version_history(content_id)

        tree = {
            'content_id': content_id,
            'total_versions': len(versions),
            'versions': []
        }

        for v in versions:
            node = {
                'version': v.version,
                'created_at': v.created_at.isoformat(),
                'created_by': v.created_by,
                'parent': v.parent_version,
                'status': v.status,
                'changes': v.changes
            }
            tree['versions'].append(node)

        return tree

    def calculate_content_diff(self, content1: str, content2: str) -> List[str]:
        """
        Calculate diff between two content strings

        Args:
            content1: First content
            content2: Second content

        Returns:
            List of diff lines
        """
        differ = difflib.unified_diff(
            content1.splitlines(keepends=True),
            content2.splitlines(keepends=True),
            lineterm=''
        )
        return list(differ)

    def audit_trail(self, content_id: str,
                    start_date: Optional[datetime] = None,
                    end_date: Optional[datetime] = None) -> List[Dict]:
        """
        Get audit trail of all changes to content

        Args:
            content_id: Content ID
            start_date: Start of audit period
            end_date: End of audit period

        Returns:
            List of audit events
        """
        versions = self.get_version_history(content_id)

        # Filter by date range if provided
        if start_date:
            versions = [v for v in versions if v.created_at >= start_date]
        if end_date:
            versions = [v for v in versions if v.created_at <= end_date]

        audit_events = []
        for v in versions:
            event = {
                'timestamp': v.created_at.isoformat(),
                'version': v.version,
                'action': 'created' if v.version == 1 else 'updated',
                'created_by': v.created_by,
                'changes': v.changes,
                'status': v.status
            }
            audit_events.append(event)

        return sorted(audit_events, key=lambda e: e['timestamp'])


# Example usage and testing
if __name__ == "__main__":
    # Create version manager
    vm = VersionManager()

    # Create initial version
    v1 = vm.create_version(
        content_id="doc:abc123:v1",
        content="Initial physics textbook content",
        changes={'type': 'initial', 'description': 'First version'},
        created_by="ocr_system"
    )
    print(f"Created v1: {v1.to_dict()}")

    # Create updated version
    v2 = vm.create_version(
        content_id="doc:abc123:v1",
        content="Updated physics textbook content with corrections",
        changes={'type': 'correction', 'description': 'Fixed OCR errors'},
        created_by="manual_review"
    )
    print(f"Created v2: {v2.to_dict()}")

    # Get version history
    history = vm.get_version_history("doc:abc123:v1")
    print(f"\nVersion history ({len(history)} versions):")
    for v in history:
        print(f"  v{v.version}: {v.created_at} by {v.created_by}")

    # Compare versions
    comparison = vm.compare_versions("doc:abc123:v1", 1, 2)
    print(f"\nVersion comparison: {comparison}")

    # Get lineage tree
    tree = vm.get_lineage_tree("doc:abc123:v1")
    print(f"\nLineage tree: {json.dumps(tree, indent=2)}")