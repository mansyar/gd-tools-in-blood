extends GdToolsTest
class_name TagGatedSuite

const TAGS = ["extended"]


func test_extended_only() -> void:
	assert_true(true, "extended tag suite")
