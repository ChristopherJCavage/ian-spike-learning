# Sully's Slow Clock

The Spark Detectives, on gears. Three chapters, one sitting each. The
comic comes before the build. Stop pages wait for Ian. The cards after
the build are the problems.

Same shape as a Snap deck (`=== splash`, `comic`, `talk`, `stop`,
`reveal`, `rule`). `pages.py check` wants a `dad:` line on every slide,
a stop right before every reveal, and a picture that exists.

series: The Spark Detectives
module: Sully's Slow Clock

## Chapter 1 -- The Mixer
part: 1

=== splash
art: renders/comic/c1-splash.png
say: The beaters will not go.
dad: Sit side by side. A click shows the next bubble, then the next page.
    Press G to show these notes.
reason: A hand mixer uses gears so a slow turn of the handle can spin
    the beaters fast, the other way.

=== comic
panel: renders/comic/c1-why.png
caption: Coco opens the mixer.
bubble: Coco @tr: Your hand is slow. The beaters need to be fast.
bubble: Sully @tl: That is what the gears are for.
dad: Point at a real mixer if you have one. The handle is the slow turn.
reason: Gears change how far one turn goes, and which way the next
    part turns.

=== talk
layout: splash
box: renders/comic/c1-touch.png
bubble: Pip @tl: The beaters go the same way as my hand!
bubble: Coco @tr: Teeth push teeth. One push.
dad: Let him take Pip's side. Do not show which way yet.
reason: One mesh reverses direction. The picture only shows the teeth
    touching.

=== stop
ask: Which way do the beaters go?
dad: Wait until he says it out loud. Then turn the page. Do not mark
    him right or wrong.

=== reveal
art: renders/comic/c1-other.png
bubble: Coco @tl: The other way. One push flips the turn.
bubble: Sully @tr: The beaters go backwards.
dad: Turn a real mixer handle if you have one, and watch the beaters.
reason: An odd number of meshes reverses the turn.

=== talk
layout: splash
box: renders/comic/c1-count.png
bubble: Coco @tl: One turn pushes 12 teeth.
bubble: Tika @tr: The big one has 36. 12, then 24, then 36.
dad: Count the three colored bites on the big gear with him.
reason: 12/36 is 1/3 of a turn. Three turns bring it home.

=== stop
ask: How many turns until the mark is home?
dad: Wait for a number. He can point at the picture from the last page.

=== reveal
art: renders/comic/c1-home.png
bubble: Tika @tr: Three turns. One third, two thirds, home.
bubble: Sully @tl: 3/3 is all the way round.
dad: Walk the three faces with a finger: 1/3, 2/3, 3/3.
reason: The driven gear is home when the teeth pushed are a multiple
    of 36.

=== rule
rule: One push flips the turn. 12, 24, 36: home in 3.
pose: tika-write
bubble: Tika: That goes in the case notes. Then we build the clock.
dad: He says the rule in his own words. Then build part 1.

## Chapter 2 -- The Wind-up Duck
part: 2

=== splash
art: renders/comic/c2-splash.png
say: The duck winds up.
dad: Same clicks as chapter 1. The duck is a row of gears.
reason: Idler gears pass the motion along. They spin, and they do not
    change the ratio of the two ends.

=== talk
layout: splash
box: renders/comic/c2-row.png
bubble: Coco @tr: Twelve teeth walk through every gear.
bubble: Pip @tl: So many gears! It must be faster!
dad: Let Pip's guess stand. The orange bites are the same 12 teeth.
reason: Every mesh in one row passes the same tooth count. Only the
    end gears set the ratio.

=== stop
ask: Is the duck faster or slower than two gears?
dad: Wait. Faster, slower, or the same are all fair guesses.

=== reveal
art: renders/comic/c2-still.png
bubble: Sully @tl: Still three. The middle gears only pass the teeth.
bubble: Tika @tr: Still the other way. Three pushes.
dad: Three pushes is still odd, so the duck still goes backwards.
reason: 12 into 36 is still 1/3. Three meshes, still reverse.

=== talk
layout: splash
box: renders/comic/c2-tan.png
bubble: Coco @tr: Move the crank onto the tan gear.
bubble: Tika @tl: One turn pushes 20 of the 36 teeth.
dad: 20 is more than half of 36, so the mark is not home.
reason: 20/36 is 5/9. The arm is home after 9 crank turns, having
    gone around 5 times.

=== stop
ask: How many turns until it is home, and which way?
dad: Wait for both: a number, and same way or other way.

=== reveal
art: renders/comic/c2-nine.png
bubble: Coco @tl: Nine turns. The arm goes around 5 times.
bubble: Sully @tr: Two pushes. The same way as the crank.
dad: Two pushes is even, so the arm matches the crank.
reason: 9 times 20/36 is 5. The idler makes the direction the same.

=== rule
rule: Middle gears pass the teeth. 20 into 36 is home in 9.
pose: tika-write
bubble: Tika: Case notes. Then we build the row.
dad: He says it back. Then rebuild part 2.

## Chapter 3 -- The Kitchen Clock
part: 3

=== splash
art: renders/comic/c3-splash.png
say: One clock. Two hands.
dad: A kitchen clock is the why: one turn, a fast hand and a slow hand.
reason: A compound train multiplies two ratios. Stuck gears share a
    shaft, so they are not a mesh.

=== talk
layout: splash
box: renders/comic/c3-stuck.png
bubble: Coco @tl: These two are stuck on one axle.
bubble: Tika @tr: They turn together. That is not a push.
dad: Point at the dashed axle. Teeth are not touching there.
reason: Coaxial gears have the same angle. A push is only a mesh.

=== stop
ask: Which way does the slow hand go?
dad: Wait. Same way as the knob, or the other way?

=== reveal
art: renders/comic/c3-ways.png
bubble: Sully @tr: Two pushes. The same way as the knob.
bubble: Pip @tl: The fast hand is one push. The other way!
dad: Count the pushes out loud: one, then two.
reason: Even meshes match the driver. Odd meshes oppose it.

=== talk
layout: splash
box: renders/comic/c3-third.png
bubble: Coco @tl: The fast hand goes a third of the way.
bubble: Tika @tr: The slow hand goes a third of that.
dad: Cover the answer. The next page asks him for the number.
reason: (1/3) * (1/3) = 1/9.

=== stop
ask: How many knob turns until the slow hand is home?
dad: Wait for a number. The fast hand being home in 3 is a hint he
    already has.

=== reveal
art: renders/comic/c3-ninth.png
bubble: Coco @tr: A third of a third is one ninth.
bubble: Sully @tl: Nine turns bring it home.
dad: Nine ninths make one turn. 3 times 3 is 9.
reason: The compound ratio is 12/36 * 12/36 = 1/9, same direction.

=== rule
rule: Stuck gears are not a push. 1/3 of 1/3 is 1/9.
pose: tika-write
bubble: Tika: Last note. Then the cards.
dad: He says it in his own words. Then the problem cards.
