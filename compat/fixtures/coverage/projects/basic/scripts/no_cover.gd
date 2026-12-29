extends Node

# gd-tools: no cover
func ignored() -> int:
	return 1

func visible(value: int) -> int:
	if value > 0:
		return value
	return 0
