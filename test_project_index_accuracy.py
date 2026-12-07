from bridge.project_index import save_project_index, load_project_index
from bridge.scanner import traverse_directories, discover_files, capture_file_metadata
from bridge.file_identifier import (
    identify_file_category,
    identify_programming_language,
    identify_configuration_format,
)

project_id = "c576a560-5225-4fd0-b327-fd0f347bdf5e"

save_project_index(project_id)
index = load_project_index(project_id)
root = index["project"]["project_root"]

live_directories = sorted(traverse_directories(root))
saved_directories = sorted(index["directories"])

generated = {
    f"indexes/{project_id}.json",
    f"indexes/{project_id}.tmp",
}

live_files = sorted(
    path for path in discover_files(root)
    if path not in generated
)
saved_files = sorted(record["path"] for record in index["files"])

live_metadata = {
    item["path"]: item
    for item in capture_file_metadata(root)
}

directory_match = live_directories == saved_directories
file_match = live_files == saved_files

metadata_match = all(
    record["size_bytes"] == live_metadata[record["path"]]["size_bytes"]
    and record["modified_at"] == live_metadata[record["path"]]["modified_at"]
    and record["error"] == live_metadata[record["path"]]["error"]
    for record in index["files"]
)

classification_match = all(
    record["category"] == identify_file_category(record["path"])
    and record["language"] == identify_programming_language(record["path"])
    and record["configuration_format"] == identify_configuration_format(record["path"])
    for record in index["files"]
)

print("DIRECTORIES MATCH:", directory_match)
print("FILE PATHS MATCH:", file_match)
print("FILE METADATA MATCH:", metadata_match)
print("CLASSIFICATIONS MATCH:", classification_match)
print("ALL ACCURACY CHECKS PASSED:", all([
    directory_match,
    file_match,
    metadata_match,
    classification_match,
]))
