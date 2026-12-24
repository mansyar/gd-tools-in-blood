extends GdToolsTest
class_name LifecycleHooksSuite

const TAGS = ["lifecycle"]
const LOG_PATH := "res://lifecycle.log"


func _log(event: String) -> void:
	var log_file := FileAccess.open(LOG_PATH, FileAccess.READ_WRITE)
	if log_file == null:
		log_file = FileAccess.open(LOG_PATH, FileAccess.WRITE)
	log_file.seek_end()
	log_file.store_line(event)
	log_file.close()


func before_all() -> void:
	_log("before_all")


func before_each() -> void:
	_log("before_each")


func after_each() -> void:
	_log("after_each")


func after_all() -> void:
	_log("after_all")


func test_lifecycle_pass() -> void:
	_log("test_lifecycle_pass")
	assert_true(true)
