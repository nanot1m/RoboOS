from core.presence import Presence
p=Presence()
assert p.step(None,0)=='N0 0'
assert p.step((44,20),1)=='hold'
assert p.step((44,20),1.3)=='A44 20'
assert p.step(None,3)=='hold'
assert p.step((44,20),4)=='T44 20'
assert p.step(None,11)=='N0 0'
assert p.step((0,0),12)=='hold'
assert p.step((0,0),13)=='R0 0'
assert p.step(None,180)=='N0 0'
assert p.step((-55,-44),200)=='hold'
assert p.step((-55,-44),201)=='A-55 -44'
