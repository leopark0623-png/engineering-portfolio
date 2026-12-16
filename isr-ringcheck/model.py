"""Readable reference model for the fixed-capacity drop-new ring."""

class RingModel:
    def __init__(self, capacity=8):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.items = []
        self.drops = 0

    def push(self, value):
        if len(self.items) == self.capacity:
            self.drops += 1
            return False
        self.items.append(value)
        return True

    def pop(self):
        if not self.items:
            return False, 0
        return True, self.items.pop(0)

    @property
    def depth(self):
        return len(self.items)

    def apply(self, action, value=0):
        if action == "P":
            accepted = self.push(value)
            output = value
        elif action == "C":
            accepted, output = self.pop()
        else:
            raise ValueError("action must be P or C")
        return action, output, int(accepted), self.depth, self.drops
