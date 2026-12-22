# Dune Hauler – defense speaker script

Speaker script for the METE 4399 graduation project defense (Community College of Qatar, Fall 2026).
It follows the 19 slides of [the presentation](Dune_Hauler_Defense_Presentation.pdf). The spoken part is about 1,280 words,
or about 10 minutes at a calm pace, which leaves time for questions inside the 15-minute slot.

**Speakers:** Mohammed Ali Alahmad (slides 1–7 and 17–19), Mubarak Al Kuwari (slides 8–16).

The time under each heading is a rough length for that slide. `[pause]` marks a short stop to let the slide land.

## 1. Dune Hauler (cover)

*Mohammed · about 0:15*

Good morning. I am Mohammed, and this is my partner Mubarak. Our project is Dune Hauler. We will show you how we gave a toy car the ability to carry water bottles.

## 2. We had to give a toy car the ability to move three full bottles

*Mohammed · about 0:35*

Our task was simple to say. Move 3 full water bottles from point A to point B, one at a time, as fast as possible. [pause]

The base had to be a toy car from a shop, so we chose this off-road car. From the start we set one rule: we keep the car closed, because its plastic clips break easily.

> Next: the plan.

## 3. The car could already drive, so it needed to grip and to lift

*Mohammed · about 0:35*

So we made a plan. The car can already drive and steer. What it cannot do is hold something and lift it. [pause]

So we needed 2 new things: gripping and lifting, and later a way to control them. And all of it had to sit on a small flat area at the front, only 91 by 62 millimetres.

> Next: the gripper.

## 4. Two test grippers taught us what the final claws needed

*Mohammed · about 0:45*

We started with the grip. To understand how grippers work, we built 2 test mechanisms. [pause]

Prototype A used gears to close 2 jaws. It opened wide, but it only held the bottle at the tips. Prototype B used a rack and pinion. It was neat, but it could not open enough for a big bottle.

So we kept the gears from A, and we changed the jaws into curved claws. Now the shape holds the bottle, and it fits any bottle from 44 to 66 millimetres.

> Next: the lift.

## 5. A parallelogram lifts the bottle without tilting it

*Mohammed · about 0:40*

Next, the lift. A single arm is simple, but the bottle tilts when the arm turns. A slide or a screw stays level, but it is heavy for a small car. [pause]

So we chose a parallelogram. Please watch the 2 links. They are the same length and always parallel, so the gripper goes up and down but never turns. And it needs only 1 motor.

> Next: is it strong enough?

## 6. Before building, the numbers showed at least twice the strength we needed

*Mohammed · about 0:45*

Before building anything, we checked that the design was viable. We took the worst case: the arm level, with a full bottle. [pause]

The lift motor needs 11.1 kilogram-centimetres and gives 25, so the safety factor is 2.25. The car will not tip forward: the margin is 2.3. And the claws need 16.5 newtons of grip, already with a factor of 2, while the servo gives about 40.

> Next: the stress analysis.

## 7. Stress analysis showed every printed part is at least 4 times stronger than needed

*Mohammed · about 0:30*

Then we ran a stress analysis on every printed part, with the load doubled for bumps. [pause] The weakest part is the arm, and it still has a safety factor of 4. So the design was ready to build.

Mubarak will tell you what happened when we built it.

> Next: building. Hand over to Mubarak.

## 8. We printed it in resin first, and the arm hit the car’s bumper

*Mubarak · about 0:35*

Thank you, Mohammed. We printed the first version in resin. When we mounted it on the car, we found our first problem. [pause]

This is our first arm. The lifter and follower links were straight, so when the arm went down, they hit the car’s front bumper. So we removed the bumper, which does not damage the car, and we bent the links upward to clear the front. You can see the new shape on the right.

> Next: the second problem.

## 9. The resin broke at the first bump, so we changed to PLA

*Mubarak · about 0:35*

Then the second problem. On paper the resin is very strong, but it stretches only 2 percent. At the first bump, it broke. [pause]

So we learned that here toughness matters more than strength. We changed to PLA, which stretches about 15 percent, and we printed it on our own printer.

> Next: the third problem.

## 10. After assembly, a servo left gripping got hot and softened its housing

*Mubarak · about 0:35*

After we attached everything, we found a third problem: heat. We left the arm holding a bottle for a long time. [pause]

The grip motor reached 63.8 degrees, and PLA starts to soften at about 54. The housing lost its shape. We reprinted it, and now we open the claws whenever we are not carrying.

> Next: the version history.

## 11. Six functional builds, each one fixing what the last one taught us

*Mubarak · about 0:30*

This table shows how the arm grew. We made about 20 CAD versions, and these 6 are the builds that changed the design. [pause]

Each one fixed what the last one taught us. Version 17 bent the links to clear the front. Version 19 added full housings and printed stops, after a motor went past its limit. And version 20 is the final one, with fits tuned for our own printer.

> Next: the control.

## 12. To calibrate and test the arm, we built an ESP32 web app

*Mubarak · about 0:35*

With the arm working, we needed an easy way to set it up. So we made a web app that runs on the ESP32. [pause]

Any phone connects to it by Wi-Fi. We use it to calibrate each motor and set its limits. And it is safe: everything starts off, and there is an emergency stop on every page.

> Next: the PS4 controller.

## 13. Phone buttons were not smooth enough, so we added a PS4 controller

*Mubarak · about 0:30*

Pressing buttons on a phone was not smooth enough to move the arm. So we added a PS4 controller to the app, by Bluetooth. This is the controller we use. [pause]

But now we had 2 controllers: one for the car and one for the arm. We still had time, so we tried to make it one.

> Next: how to reach the car.

## 14. To get one controller without opening the car, we looked at the car’s remote

*Mubarak · about 0:40*

We did not want to open the car. It is fragile, and it already stopped working once. So we had to think outside the car. [pause]

One option was to capture the radio signal and replay it. We tried, but it needs special hardware and experience that we did not have. The other option was the remote itself. So we took the remote apart.

> Next: what we found inside.

## 15. Inside the remote were four switches, so electronic relays press them for us

*Mubarak · about 0:40*

Inside, we found something simple: just 4 switches. Forward, reverse, left and right. [pause]

So we did not need to understand the radio at all. We put an optocoupler across each switch. It works like a small electronic relay. When the ESP32 turns it on, the remote thinks a finger pressed the button.

The second photo shows how we wired it: the ESP32 and the 4 optocouplers on a breadboard, connected to the remote board.

> Next: the full system.

## 16. Now one PS4 controller drives the car and the arm as one system

*Mubarak · about 0:45*

Then we connected everything as one system, and these photos show that stage. [pause] The PS4 controller talks to the ESP32. The ESP32 moves the 2 arm motors, and presses the 4 car buttons through the optocouplers.

At this stage we also updated the app. Now any PS4 key can be assigned to the car buttons. We also added a replay feature, but we have not tested it yet in this version.

We checked that everything worked together before the final assembly. Mohammed will show you the results.

> Next: results. Hand over to Mohammed.

## 17. In three timed tests, all 9 bottles arrived, and we got 43.7 % faster

*Mohammed · about 0:50*

Here are our timed tests. Each test moved 3 bottles, and each colour is 1 bottle. [pause]

Test 1 took 3 minutes and 5 seconds. The long middle bar is a bottle we gripped badly and had to grip again. In Test 2 we had a routine, and it took 1 minute 44. That is 43.7 percent faster. Test 3 was longer, 5 metres with a turn, and it took almost the same time.

All 9 bottles arrived, and none was dropped. These timed runs used 2 controllers. The 1-controller version came after them.

> Next: what we learned.

## 18. Every problem we met led to a design decision

*Mohammed · about 0:35*

To sum up, every problem we met led to a decision. [pause] The bumper changed the arm’s shape. The broken resin changed the material. The heat changed how we use the grip. And 2 controllers led us to the remote.

Next, we would add a fail-safe that stops the car if the link is lost, and a time limit for the grip.

> Next: close.

## 19. A toy car from a shop can now pick up, carry and place a bottle

*Mohammed · about 0:15*

So a toy car from a shop can now pick up, carry and place a full bottle, with 1 controller, and without opening the car. [pause] Thank you for listening. We are happy to take your questions.

## Likely questions

If asked: answer first in 1 sentence, then give 1 reason.

- **Why not open the car?** It is fragile, its clips break, and it stopped working once. Keeping it closed was our rule from the start.
- **What is your safety factor?** 2.25 on the lift motor, 2.3 on tipping, and 4.0 on the weakest printed part.
- **Why PLA if it softens at about 54 degrees?** It is tough and cheap to reprint. The heat came from leaving the grip on, so we now release it, and next we add a time limit.
- **What happens if the controller disconnects?** The arm stops. The car has no fail-safe yet; that is our first next step.
- **Why optocouplers and not relays?** They are small, silent and need about 3.8 milliamps, so the ESP32 drives them directly.
- **How much faster is 1 controller?** We have not timed it yet. The timed runs used 2 controllers.
- **Why did the signal replay not work?** It needs radio hardware and experience that we did not have, so the remote was the simpler path.
