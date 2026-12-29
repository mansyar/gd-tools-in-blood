extends Node

var health: int = 10

func heal(amount: int) -> void:
	if amount > 0:
		health += amount
	else:
		health = 0
	for i in range(2):
		health += i
	while health > 20:
		health -= 1
	var label := "ok" if health > 0 else "down"
	assert(health >= 0, "health must be non-negative")
	match health:
		0:
			health = 1
		_:
			pass
	var enabled := true and health > 0
	print(label, enabled)
