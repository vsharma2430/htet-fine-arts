# 10. Blood Relations, Directions and Ranking

## रक्त संबंध

Draw a vertical family chart:

- above = parent/ancestor
- below = child/descendant
- same line = sibling

Symbols:

- male: square
- female: circle
- marriage: horizontal
- offspring: vertical

Use names, not pronouns alone.

| Statement | Meaning |
|---|---|
| A is brother of B | B can be male/female |
| A is sister of B | B can be male/female |
| A is son of B | B is parent |
| A is only son | no male sibling |
| A is daughter of B | B is parent |

Relationship method:

1. fix ground person
2. expand backward/forward
3. eliminate impossible genders
4. answer nearest relation

## दिशा ज्ञान

Direction order: North, East, South, West.

- left/right of facing direction:
  - facing North: left West, right East
  - facing South: left East, right West
  - facing East: left North, right South
  - facing West: left South, right North

Use coordinate axes:

- East = +x
- West = -x
- North = +y
- South = -y

Shortest distance: `sqrt(x²+y²)`.

## क्रम और रैंकिंग

For a total of N students:

`position from start + position from end - 1 = number in overlap`

If person is between two known ranks, sum ranks and use duplicates carefully.

Examples:

- left/right ranks: convert from left to right using `N-position+1`
- same rank from both ends: one person sits both sides
- before/after: if A is 3rd before B, B = A+3

**Linear ranking caveat:** a person count can be below/above, so verify whether rank is by merit or row position.
