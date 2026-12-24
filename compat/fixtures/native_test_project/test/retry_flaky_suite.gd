extends GdToolsTest
class_name RetryFlakySuite

const TAGS = ["retry"]
const MARKER_PATH := "res://.flaky_attempt"


func test_recovers_on_retry() -> void:
	if not FileAccess.file_exists(MARKER_PATH):
		var marker := FileAccess.open(MARKER_PATH, FileAccess.WRITE)
		marker.store_line("first attempt")
		marker.close()
		assert_true(false, "first attempt fails")
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(MARKER_PATH))
		assert_true(true, "retry recovers")
