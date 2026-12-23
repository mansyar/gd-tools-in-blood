extends GdToolsTest
class_name PassFailSkipSuite

const TAGS = ["smoke", "unit"]


func test_passes() -> void:
	assert_true(true)
	assert_eq(2 + 2, 4)


func test_fails() -> void:
	assert_eq(1, 2, "intentional fixture failure")


func test_skips() -> void:
	skip_test("fixture skip reason")


func test_pending() -> void:
	pending_test("fixture pending reason")
