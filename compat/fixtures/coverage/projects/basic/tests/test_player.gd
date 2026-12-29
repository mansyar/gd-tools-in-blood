extends GutTest

func test_heal() -> void:
	var player := Node.new()
	assert_eq(player.get("health"), null)
