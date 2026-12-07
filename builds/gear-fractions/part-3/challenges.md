# Challenges -- Sully's Slow Clock, part 3

After step 9. The cards carry on from part 2's, so they start at 5.

Card 5 is the "same way" idea done properly. In one row of gears the arm
always went the other way, because every push flips the turn and there
was always an odd number of pushes. Two gears stuck on one axle turn
together without a push, so here the slow hand is two pushes from the
knob and turns the same way.

solution camera: 20 200

```
card | kind | rung | goal | solution | claim | dial | asks | grown-up
5 | GUESS | compound-direction | Turn the knob the way a clock goes. Which way does the slow hand go? | model.ldr | 32270#1 32498#2 1/9 same; 32270#1 32498#1 1/3 reverse | - | way | Count the pushes. The knob's small gear pushes the first big gear: one push, the other way. The small gear behind that big gear is on the same axle, so it just turns with it: that is not a push. It pushes the second big gear: two pushes, so the slow hand goes the same way as the knob. The fast hand is only one push away, so it goes the other way.
6 | GUESS | compound-count | The fast hand is back on its dot every 3 turns. How many turns of the knob until the slow hand is back on its dot? | model.ldr | 32270#1 32498#2 1/9 same; 32270#1 32498#1 1/3 reverse | - | number | 9. Each time the fast hand goes all the way round, the slow hand goes a third of the way. Three trips of the fast hand bring the slow hand home: 3, 6, 9 turns.
7 | WHY | ratio-compound | Why does the slow hand need 9 turns? Use the fast hand to say why. | model.ldr | 32270#1 32498#2 1/9 same | - | say | The slow hand's gear is turned by a small gear that turns with the fast hand, so the slow hand goes a third of whatever the fast hand goes. One turn of the knob moves the fast hand a third, and the slow hand a third of a third: one ninth. Nine ninths make a whole turn. 1/3 of 1/3 is 1/9, and 3 times 3 is 9.
```
