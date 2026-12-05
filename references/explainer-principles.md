# How to explain an advanced post visually: research notes

Collected 2026-12-05. These shape what blog-visual produces. Each rule names where it comes from.

## The job

Teach, don't summarise. A summary makes the post shorter; an explanation leaves the
reader able to say *why* the system works and *why* it broke. Simplify for
understanding, never by dumbing down: the goal is to raise the reader's level (Nicky Case).

## Structure

1. **Open with a question the reader cares about**, and make them want the answer before
   explaining (Case). For an engineering post: the moment it hurt ("177 nodes, pager never sleeps").
2. **Pre-train the vocabulary.** Give names and key features of the core parts *before* the
   main walkthrough (Mayer, pre-training principle). One small visual per term; never five
   new terms in one paragraph (Julia Evans, "too many concepts at once").
3. **Start from the simplest working setup, then add one complication at a time.** Each new
   piece is introduced as the answer to a problem with the previous one: one server → it drops
   requests → add a second → round robin fails under variance → queues… (Sam Rose, samwho.dev).
4. **Chain steps with "therefore" / "but", never "and then"** (Case). Every "but" is a twist.
5. **Start concrete, climb the ladder of abstraction slowly, step back down when it gets thin**
   (Bret Victor; Case). Begin from something the reader has done, not a definition (Evans).
6. **Every claim gets a why.** No feature lists, no unsupported statements (Evans).
7. **Big picture first, then one zoomed figure per subsystem**, or simple first and add detail per
   figure (Google tech-writing course).
8. **End with the reusable lesson and what's still unknown.** Optionally a playground (Case, Rose).

## Each visual

- **Caption first.** Write the takeaway sentence, then draw the figure that proves it. If the
  figure doesn't show the caption's point, it's decoration (Google).
- **One idea per figure**, about a paragraph or five bullets' worth (Google; Evans).
- **Words sit on the thing they describe**: labels in the diagram, not in a legend or a far paragraph
  (Mayer, spatial contiguity: 9 of 9 experiments).
- **Signal what to look at**: highlight, dim the rest, one callout (Mayer, signaling; Google).
- **Congruence**: the shape of the visual matches the shape of the idea (Tversky et al. 2002).
  Who-talks-to-whom → diagram. What-happens-in-order between parties → sequence. How data is
  laid out → layout/bit diagram. How a number changed → scaled bars. Options → table.
- **Arrows**: split call and return; label returns with what comes back (Google).
- **Real examples, real numbers** from the post, never toy ones (Evans).
- **Don't rely on colour alone**; keep contrast (Google).

## Picking the visual by what you need to show

| The idea is about… | Use | Animate? |
|---|---|---|
| which parts exist and who calls whom | architecture diagram | flow dots on the path in focus |
| what happens in order between parties (request, retry, handshake, dual write) | sequence diagram | messages travel one at a time, step by step |
| load, contention, queues, hot spots | flow simulation (dots into boxes, queues filling) | yes: this is change over time |
| many-to-one / one-to-many (coalescing, fan-out) | mechanism figure | yes, a short loop |
| states and transitions (failover, leader election, migration phases) | state machine | highlight the current state per step |
| how data or an ID is laid out (partition key, bucket, bitfield) | layout / bit diagram | no, or reveal parts in order |
| which piece lives where (shard → server, key → node) | architecture or layout, not a flow | no |
| a number before vs after | bars on one scale | grow bars once when seen |
| a few options with trade-offs | comparison table | no |
| events across weeks or months | timeline | no |

Chart choice for numbers follows the FT Visual Vocabulary: pick by the relationship
(change over time, magnitude, part-to-whole, ranking, distribution, flow).

## Animation

- **Animate only when the concept *is* change in time or space** (Tversky: congruence). Otherwise a
  static figure plus discrete steps is understood better: people think of events as discrete steps
  (Tversky, apprehension principle).
- **Learner-paced segments beat one continuous stream** (Mayer, segmenting). Give each animated
  figure play/pause/step and let the reader replay (Rose).
- **Slow enough to perceive**: explanatory motion 400–700ms per move; UI feedback 200ms.
- **Smooth = transform and opacity only**, eased (ease-out to arrive, ease-in-out to travel).
  Springs only for small UI moments (Josh Comeau; Chrome guidance).
- **Respect `prefers-reduced-motion`**: show the end state and keep the step controls.
- **Mobile**: compute heights from `innerHeight`, not `vh`; avoid hover-only details (Pudding).

## Navigation

Scroll vs stepper is a false choice (Zan Armstrong). Scrolling is the native way to read a page
(Pudding); discrete steps are how people understand processes (Tversky; Kosara). So: the page
scrolls through stacked figures, and each animated figure has its own step and play controls
(the samwho.dev pattern). Keep each sequence short; long sequences tire readers (Pudding).

## What makes explanations confusing (avoid)

From Julia Evans: inconsistent assumed knowledge, strained multi-part analogies, decorative
illustrations on serious text, toy examples, jargon that sounds precise but says nothing, missing
the one key idea, five concepts in one paragraph, starting abstract, claims without proof,
no examples, showing a wrong approach without flagging it, what-without-why.

## Sources

- Mayer, research-based principles for multimedia instruction: https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf
- Tversky, Morrison & Betrancourt, "Animation: can it facilitate?" (2002): https://faculty.washington.edu/aragon/classes/hcde411/w13/readings/Tversky_AnimationFacilitate_IJHCS02.pdf
- Nicky Case, "How I make an explorable explanation": https://blog.ncase.me/how-i-make-an-explorable-explanation/
- Sam Rose, "Load Balancing": https://samwho.dev/load-balancing/
- Julia Evans, "Patterns in confusing explanations": https://jvns.ca/blog/confusing-explanations/
- Julia Evans, "How I write useful programming comics": https://jvns.ca/blog/2020/12/05/how-i-write-useful-programming-comics/
- Google technical writing, "Illustrating": https://developers.google.com/tech-writing/two/illustrations
- The Pudding, "Responsive scrollytelling best practices": https://pudding.cool/process/responsive-scrollytelling/
- Zan Armstrong, "Why choose? Scrollytelling & steppers": https://medium.com/@zanarmstrong/why-choose-scrollytelling-steppers-155a59dd97fe
- Bret Victor, "Up and Down the Ladder of Abstraction": https://worrydream.com/LadderOfAbstraction/
- Hohman et al., "Communicating with Interactive Articles" (Distill 2020): https://distill.pub/2020/communicating-with-interactive-articles/
- FT Visual Vocabulary: https://github.com/Financial-Times/chart-doctor/blob/main/visual-vocabulary/README.md
- Josh Comeau, springs and linear(): https://joshwcomeau.com/animation/linear-timing-function
