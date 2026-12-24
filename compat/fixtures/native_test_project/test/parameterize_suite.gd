extends GdToolsTest
class_name ParameterizedSelectorSuite

const TAGS = ["parameterized"]


func before_all() -> void:
	parameterize(["value", "label"], [[1, "admin"], [2, "user"]])


func test_ranked(value: int, label: String) -> void:
	assert_true(value > 0)
	assert_true(label != "")
