"""The allowed tag list (from the data dictionary) and validation helpers."""

ALLOWED_TAGS = ["woodworking", "electronics", "3d_printing", "laser_cutting",
                "textiles", "metalwork", "software", "repair"]

# A word that, if found in an area's name, links the area to a tag.
AREA_NAME_HINTS = {"woodworking": "wood", "electronics": "electronic", "3d_printing": "3d",
                   "laser_cutting": "laser", "textiles": "textile", "metalwork": "metal"}


def clean_tags(tags):
    """Keep only allowed tags, lower-cased, without duplicates, in allowed-list order."""
    if not isinstance(tags, list):
        return []
    wanted = {str(t).strip().lower() for t in tags}
    return [t for t in ALLOWED_TAGS if t in wanted]


def tags_for_area(area_name, tags):
    """Tags that match an area by name, e.g. 'metalwork' for 'Metal shop'."""
    name = str(area_name).lower()
    return [t for t in tags if t in AREA_NAME_HINTS and AREA_NAME_HINTS[t] in name]
