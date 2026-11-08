"""Keep test prerequisites outside the assertion channel used for plant credit."""


def prerequisite(condition, message):
    if not condition:
        raise RuntimeError(message)
