extends GdToolsTest
class_name PerTestTimeoutSuite

const TAGS = ["timeout"]


func test_times_out() -> void:
	await wait_seconds(2.0)
	assert_true(true, "unreachable after timeout")
