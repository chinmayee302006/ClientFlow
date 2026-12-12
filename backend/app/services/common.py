from bson import ObjectId
from bson.errors import InvalidId

from app.core.exceptions import ValidationError
from app.schemas.common import CreatedBy, CreationSource


def parse_object_id(raw_id: str, field_name: str = "ID") -> ObjectId:
    """Validate and convert a string ID into a MongoDB ObjectId."""
    try:
        return ObjectId(raw_id.strip())
    except (InvalidId, AttributeError, TypeError) as exc:
        raise ValidationError(f"Invalid {field_name} format.") from exc


def resolve_creation_source(created_by: CreatedBy) -> CreationSource:
    """Map actor identifier to human-readable creation source."""
    return "mcp" if created_by == "claude_mcp" else "manual"
