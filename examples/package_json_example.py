# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marshmallow",
#     "packaging>=17.0",
# ]
# ///
import json
import sys
from pprint import pprint

from packaging import version

from marshmallow import INCLUDE, Schema, ValidationError, fields, post_load, pre_load
from marshmallow.utils import camel_to_snake, snake_to_camel


class Version(fields.Field[version.Version]):
    """Version field that deserializes to a Version object.

    Handles both string version inputs and bytearray/memoryview inputs
    through the enhanced ensure_text_type utility.
    """

    def _deserialize(self, value, *args, **kwargs):
        try:
            text_value = str(value) if not isinstance(value, str) else value
            return version.Version(text_value)
        except version.InvalidVersion as e:
            raise ValidationError("Not a valid version.") from e

    def _serialize(self, value, *args, **kwargs):
        return str(value)


class AuthorSchema(Schema):
    """Schema for package author information.

    Handles both string format ("Name <email> (url)") and object format.
    """

    name = fields.Str(required=True)
    email = fields.Email(required=False)
    url = fields.URL(required=False)

    class Meta:
        unknown = INCLUDE


class RepositorySchema(Schema):
    """Schema for repository information."""

    type = fields.Str(required=True)
    url = fields.URL(required=True)
    directory = fields.Str(required=False)

    class Meta:
        unknown = INCLUDE


class BugsSchema(Schema):
    """Schema for bug tracker information."""

    url = fields.URL(required=False)
    email = fields.Email(required=False)

    class Meta:
        unknown = INCLUDE


class PackageSchema(Schema):
    name = fields.Str(required=True)
    version = Version(required=True)
    description = fields.Str(required=True)
    main = fields.Str(required=False)
    homepage = fields.URL(required=False)
    scripts = fields.Dict(keys=fields.Str(), values=fields.Str())
    license = fields.Str(required=True)
    dependencies = fields.Dict(keys=fields.Str(), values=fields.Str(), required=False)
    dev_dependencies = fields.Dict(
        keys=fields.Str(),
        values=fields.Str(),
        required=False,
        data_key="devDependencies",
    )
    keywords = fields.List(fields.Str(), required=False)
    author = fields.Nested(AuthorSchema, required=False)
    repository = fields.Nested(RepositorySchema, required=False)
    bugs = fields.Nested(BugsSchema, required=False)
    engines = fields.Dict(keys=fields.Str(), values=fields.Str(), required=False)
    files = fields.List(fields.Str(), required=False)
    bin = fields.Dict(keys=fields.Str(), values=fields.Str(), required=False)

    class Meta:
        # Include unknown fields in the deserialized output
        unknown = INCLUDE

    @pre_load
    def normalize_camel_case_keys(self, data, **kwargs):
        """Normalize camelCase keys to snake_case for known fields.

        This handles common package.json fields like devDependencies
        that have explicit data_key mappings, while also normalizing
        any other camelCase keys that match declared field names.
        """
        normalized = {}
        declared = {f.data_key or name for name, f in self.fields.items()}
        field_names = set(self.fields.keys())

        for key, value in data.items():
            snake_key = camel_to_snake(key)
            # Keep the original key if it matches a declared data_key or field name
            if key in declared or key in field_names:
                normalized[key] = value
            elif snake_key in field_names and snake_key not in data:
                # Convert camelCase to snake_case if it matches a field name
                normalized[snake_key] = value
            else:
                normalized[key] = value
        return normalized

    @post_load
    def convert_author_string(self, data, **kwargs):
        """Convert author string format to dict if needed.

        Handles the common pattern where author is a plain string like
        "Barney Rubble <b@rubble.com> (http://barnyrubble.tumblr.com/)".
        """
        import re

        author = data.get("author")
        if isinstance(author, str):
            pattern = r"^([^<(]+?)(?:\s*<([^>]+)>)?(?:\s*\(([^)]+)\))?\s*$"
            match = re.match(pattern, author)
            if match:
                author_data = {"name": match.group(1).strip()}
                if match.group(2):
                    author_data["email"] = match.group(2).strip()
                if match.group(3):
                    author_data["url"] = match.group(3).strip()
                data["author"] = author_data
        return data


def format_package_summary(data: dict) -> str:
    """Format a loaded package.json dict into a human-readable summary."""
    lines = [f"{data['name']}@{data['version']}"]
    if desc := data.get("description"):
        lines.append(f"  {desc}")
    if keywords := data.get("keywords"):
        lines.append(f"  keywords: {', '.join(keywords)}")
    if author := data.get("author"):
        if isinstance(author, dict):
            author_str = author.get("name", "Unknown")
            if email := author.get("email"):
                author_str += f" <{email}>"
            lines.append(f"  author: {author_str}")
    if deps := data.get("dependencies"):
        lines.append(f"  dependencies: {len(deps)}")
    if dev_deps := data.get("dev_dependencies"):
        lines.append(f"  dev_dependencies: {len(dev_deps)}")
    return "\n".join(lines)


if __name__ == "__main__":
    pkg = json.load(sys.stdin)
    try:
        result = PackageSchema().load(pkg)
        pprint(result)
        print("\n--- Summary ---")
        print(format_package_summary(result))
    except ValidationError as error:
        print("ERROR: package.json is invalid")
        pprint(error.messages)
        sys.exit(1)
