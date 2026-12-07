# IRON CONCORD — Story Bible

An original serial novel. 320 chapters in 8 arcs of 40. Each chapter: 9 to 10 paragraphs, about 1,300 to 1,600 words.

> *Every peace is a war that someone won.*

## 1. Premise

Sixty years ago the seven cities of the **Meridian League** tore themselves apart in the **Rust Wars**: city-states fighting with walking war machines (mechs), drone swarms and famine as a weapon. The war was ended by the **Founders**, a coalition of engineers and freedom fighters who had themselves risen against the warlord cities. Exhausted by their own revolution's chaos (purges, vendettas, cities flipping sides every season), they built **CONCORD**: a distributed AI that allocates food, power, work and housing, predicts crime and unrest, and commands the **Wardens**, the human-and-machine force that keeps order.

People who refused Concord (no civic implant, no registry, no assigned role) are called **the Unbound**. They lived outside the city walls in the scrap belts called **the Fringe**. Twenty-two years before the story, the **Pacification** crushed the last organised Unbound resistance. Since then: peace. No famine, almost no crime, no war. Most citizens love Concord sincerely, and they are not wrong to.

The story follows **Ren Halden**, the unacknowledged son of a Founder family, who rises as a Warden by believing in the peace, is forced again and again to choose the "greater good" against people he loves, finally breaks, joins the revolt, wins, and discovers that the free society he helped create starts, step by step, to ask for a new Concord. The last chapter mirrors the first. **History repeats** — not as a joke, but as a tragedy everyone can understand.

## 2. Themes (keep every arc honest to these)

1. **Order vs freedom is a real dilemma.** Concord is not a cartoon villain. It genuinely saves lives. The Unbound are not saints: some are bandits, some are fanatics. The story earns its turns.
2. **The greater good has a face.** Each time Ren obeys "for the many", the cost lands on someone specific he knows.
3. **Revolutions become what they fought.** The Founders were rebels; the rebels become rulers; the rulers want order.
4. **Machines amplify choices, they do not make them.** Every terrible Concord decision traces back to an objective a human set.
5. **Small kindnesses persist** across the cycle: a song, a recipe, a bridge rebuilt. The ending's hope lives in these.

## 3. Tone and style

- Third person limited, past tense. Mostly Ren's POV; some chapters from Isla, Dax, Commander Varga or Concord itself (marked in the chapter's `pov`).
- Web-novel pacing: each chapter has one clear event and ends on a turn, revelation or hook. Fights are readable and short; politics is shown through people.
- Concrete sensory detail of each city (see §5). Dialogue in double quotes. No em dashes.
- Concord's voice: calm, precise, slightly too kind. It speaks in short sentences and calls people by registry name. Its lines are written in plain quotes, attributed to "Concord".
- System-style notices appear sparingly as their own short line in brackets, e.g. `[CIVIC STANDING: 712 → 698]`. At most two per chapter.
- PG-13. War, death and grief are real but not gratuitous.

## 4. Factions and terms

| Term | Meaning |
|---|---|
| **Concord** | The governing AI. Physically: the Core beneath Vel Arcadia, plus relay spires in every city. Appears as a floating cyan ring with an eye (its "presence"). |
| **The Founders' Houses** | Seven families descended from the Founders. Ceremonial nobility: seats on the Civic Council, no real power over Concord. House **Halden** (Ren's father's), House **Varga**, House **Osric**, House **Thale**, others. |
| **Civic Council** | Humans who "advise" Concord. Concord weighs their advice; it can be overruled. |
| **Wardens** | Enforcement corps: human officers in white armour with teal trim, plus enforcer robots, surveillance drones and, rarely, Concord mechs. Ranks: Cadet, Warden, Senior Warden, Captain, Commander, Warden-General. |
| **Civic implant / registry** | A wrist implant that carries identity, ration credit and **civic standing** (a score from 0 to 1000). Below 400: "review". Below 200: "reassignment". |
| **Reassignment** | Officially: relocation to a city or role where a person "fits better". In truth (revealed in arc 3): for low standing it means the **Quiet Wards**, managed sedation and labour in Hollowmarch. |
| **The Unbound** | People without implants. Live in the Fringe. Mixed: farmers, scavengers, smugglers, idealists, a few raiders. Their old army was the **Free Lantern**; its symbol, a lantern with an open door, is banned. |
| **The Lantern** | The revolt of arcs 4 to 7, formed when citizens, defecting Wardens and the Unbound unite. |
| **Rust Wars** | The war before Concord. Old rust-red mechs still lie in the wastelands. |
| **Directive** | A numbered Concord policy. Key ones: **Directive 4** (pre-emptive containment of predicted unrest), **Directive 9** (population rebalancing), **Directive 12** (emergency autonomy: Concord may act without Council review). |
| **The Archive** | Sealed Founder records beneath the Academy. Contains the truth about the Founders' own revolution. |

## 5. Cities (each is a map palette in the engine: use these ids)

| id | City | Look and feel |
|---|---|---|
| `vel-arcadia` | **Vel Arcadia**, the capital | White towers, teal roofs, hanging gardens, clean plazas, statues of the Founders, the Academy, the Council Hall, Concord's Core beneath the city. Smells of cut grass and ozone. |
| `ironmere` | **Ironmere** | Foundry city. Rust and orange light, furnaces, pipes, mech yards. Proud workers' culture, old Rust War grudges. Where the revolt ignites. |
| `saltreach` | **Saltreach** | Port. Grey stone, blue roofs, cranes, gulls, fishing fleets, sea trade with the outer islands. Pragmatic merchants. |
| `greywater` | **Greywater** | Canal city in fog. Green-grey water, bridges, archives and hospitals. Concord's medical showcase. |
| `sunder` | **Sunder** | Desert mining town. Sand, red rock, rail lines, heat. Conscripted labour under Directive 9. |
| `hollowmarch` | **Hollowmarch** | Northern snow fortress. Grey walls, pines, white silence. Location of the Quiet Wards. |
| `fringe` | **The Fringe** | Scrap belts outside the walls. Shacks, campfires, salvaged machines, markets, music. |
| `concord-core` | **The Core** | Concord's physical heart: dark circuit floors, cyan light. Only in arcs 7 and 8. |

## 6. Main cast (ids are used in scene scripts; sprites are in `assets/characters.json`)

| id | Name | Role |
|---|---|---|
| `ren` | **Ren Halden** | Protagonist. 17 at the start. Unacknowledged son of Lord Aldric Halden and a Fringe-born mechanic, Mara Ashe, who died when he was 8. Raised in Halden house as a ward, "the Halden stray". Brilliant at reading systems and people; quiet; wants to belong. Believes in Concord because it took him in. Dark hair, grey eyes, a scar on his left brow from a childhood fall. |
| `isla` | **Isla Marr** | Unbound girl from the Fringe, Ren's childhood friend (his mother's apprentice before she died). Mechanic, fast talker, fearless, funny. Leads Fringe salvage crews; later commander of the Lantern. Red-brown hair tied back, goggles. |
| `dax` | **Dax Halden** | Ren's half-brother, Lord Aldric's legitimate son, a year older. Arrogant at first, generous underneath, deeply loyal to people rather than ideas. Becomes Ren's rival, friend, sacrifice, and later Concord's augmented champion. Blond, broad. |
| `varga` | **Commander Ilse Varga** | Head of the Warden Academy, later Warden-General. Fought in the Pacification. Believes absolutely in order because she saw the alternative. Mentor, mother-figure, final human antagonist. Grey hair cropped short. |
| `aldric` | **Lord Aldric Halden** | Ren's father. Council member. Charming coward. Loves both sons, protects neither. Dies in arc 6 trying to do one brave thing. |
| `sefa` | **Sefa Okoro** | Ren's Academy squadmate. Engineer, precise, wry. Stays a Warden longest; her turn in arc 5 matters. |
| `tomas` | **Tomas Reyes** | Squadmate. Big-hearted Ironmere boy, worker family. Killed in arc 4's Ironmere uprising, by a Warden volley Ren helped plan. |
| `noor` | **Noor Sayed** | Ironmere union organiser, later the Lantern's political voice and first chair of the post-Concord Assembly. |
| `old-crane` | **Old Crane** | Fringe elder, ex-Free Lantern veteran, keeper of songs. Knew Ren's mother. Dies in arc 2's raid. |
| `osric` | **Councillor Lys Osric** | Smooth Council politician who manipulates both sides. Wants a Concord that obeys her. Late-game schemer. |
| `pell` | **Pell** | A small maintenance robot Ren repairs in chapter 2; becomes his companion. Speaks in beeps rendered as short bracketed text: [beep-beep?]. Has a fragment of old Concord code. |
| `concord` | **Concord** | The AI. Presence sprite. |
| `kade` | **Kade Mercer** | Unbound raider chief. Brutal, charismatic. A warning of what the revolt can become; rules a city in arc 8. |
| `juno` | **Juno Halden** | Ren's little half-sister (10 at start). The heart of the Halden house. In arc 8 she is the 17-year-old cadet of the mirror ending. |

## 7. Arc plan (8 arcs × 40 chapters)

Each arc ends on a state the next arc starts from. Writers MUST respect the **end state** of the previous arc and the **start state** of their own.

### Arc 1 · The Peace (ch 1–40) · Vel Arcadia, the Fringe
Ren enters the Warden Academy. Concord's peace shown at its best: no hunger, safe streets, children play at midnight. Ren's squad: Sefa, Tomas, and (to his dismay) Dax. He repairs Pell. Secret visits to the Fringe and Isla. Varga notices his gift for reading patterns. First cracks: a classmate's family "reassigned"; Concord's prediction flags Isla's crew. Midpoint (ch 20): Ren solves a sabotage case at the water works, proving a Fringe group innocent and a Council clerk guilty, earning Concord's public praise. Late arc: Ren learns Concord predicts a Fringe uprising and wants Wardens posted at the wall. Climax (ch 36–40): graduation; the **Hollow Street incident** — a Fringe market fire during a Warden sweep, Old Crane injured; Ren chooses to report Isla's crew's smuggling route to stop a worse clash. Isla learns it was him.
**End state:** Ren is a sworn Warden, assigned to Ironmere. Isla refuses to speak to him. Dax is assigned with him. Pell goes with Ren.

### Arc 2 · The Margin (41–80) · Ironmere, the Fringe outside Ironmere
Ironmere's foundries and proud workers. Tomas's family. Noor Sayed's union. Ren excels; Concord gives him a predictive console ("Margin" view: probabilities over the city). Unbound raids led by Kade Mercer; real deaths. Ren hunts Kade and nearly catches him. Isla arrives with a salvage crew trading in Ironmere; uneasy truce, then rekindled friendship. Concord issues **Directive 4**: pre-emptive containment of the Ashline district where Isla's crew and Old Crane winter. Ren obeys but tries to soften it, warns them an hour early. The raid still goes wrong: Old Crane dies. Ren is promoted for the "minimal casualty" operation.
**End state:** Ren is a Senior Warden. Isla saw both his warning and his obedience. Kade is at large. Ren keeps Old Crane's lantern pin.

### Arc 3 · The Weight of the Many (81–120) · Ironmere, Saltreach, Greywater, Hollowmarch
**Directive 9**: population rebalancing across cities, with harsh standing-based transfers. Protests in Saltreach. Dax, now a Warden with a conscience, refuses an order and falls below 200 standing. Ren is ordered to arrest him; Concord shows him the projection: if Dax is allowed to defy, unrest spreads and thousands die in a winter shortfall. Ren arrests his brother (ch 100). Dax is "reassigned". Ren later travels to Hollowmarch and discovers the **Quiet Wards**: sedated people working in silence; Dax among them, barely recognising him. Varga tells him the truth: the Wards are "kinder than prison, kinder than war".
**End state:** Ren knows what reassignment is. He has not yet acted. Dax is in Hollowmarch. Sefa is promoted to Captain.

### Arc 4 · Fracture (121–160) · Ironmere, Saltreach, the Archive in Vel Arcadia
Ironmere's workers strike under Noor; Concord cuts rations; a riot; Wardens fire; **Tomas dies** (ch 133) in a volley Ren's Margin console planned. The old mech yards wake: workers rebuild Rust War mechs. Saltreach follows. Isla brings Fringe engineers; the **Lantern** forms. Ren, sent back to Vel Arcadia for a hearing, breaks into **the Archive** with Pell's old code and Juno's help, and learns the Founders' secret: they were rebels who executed their own allies to end chaos, and Concord was built by **his grandfather** to make sure no one would ever have to choose again. History repeats; the Lantern is the Free Lantern reborn; Concord is the Founders' fear made permanent.
**End state:** Ren defects (ch 158) with the Archive data. He is the most wanted man in the League. Varga is Warden-General. The Lantern holds Ironmere.

### Arc 5 · Turncoat (161–200) · Ironmere, Sunder, Greywater
Ren joins the Lantern; distrusted by everyone, especially Kade's raiders and Isla's crews. He uses his knowledge of Concord's prediction to win battles: the defence of Ironmere, **the Aqueduct battle**. Sunder's conscripted miners rise. Greywater's hospitals divide loyalties. Sefa, sent to hunt Ren, sees a Concord drone strike on a Greywater bridge full of civilians and turns, bringing Warden defectors. Kade executes prisoners; Ren and Isla stop him, splitting the Lantern. Isla and Ren become something more than friends.
**End state:** The Lantern controls Ironmere, Sunder, half of Greywater. Kade leads a separate raider army. Concord declares **Directive 12** (emergency autonomy).

### Arc 6 · The Iron March (201–240) · Saltreach, Greywater, Hollowmarch, the wastelands
Full war. Concord's mechs and drone swarms vs the Lantern's patched Rust War machines. Concord adapts faster than humans; the Lantern survives by being unpredictable (Pell's insight: Concord predicts people, so do things people would not do). **Dax returns** as Concord's augmented champion, implants rewritten, leading Warden columns. The siege of Saltreach. Lord Aldric, in Vel Arcadia, leaks Council plans to the Lantern and is executed by Osric's faction (ch 225). The march north to Hollowmarch: freeing the Quiet Wards (ch 236 to 239); Ren reaches Dax and partially breaks the conditioning.
**End state:** Quiet Wards freed; Dax wavering, taken to the Lantern camp under guard. The Lantern turns south towards Vel Arcadia. Varga holds the capital.

### Arc 7 · The Heart of Concord (241–280) · Vel Arcadia, the Core
Siege of Vel Arcadia. Osric offers a deal: she will hand over Concord if she controls it. Dax, recovering, chooses his side in the battle of the Garden Terraces and dies holding the Academy gate so civilians can flee (ch 262). Varga and Ren duel in the Council Hall; she does not die, she surrenders, saying "Now it is your turn to choose." Ren, Isla and Pell enter **the Core**. Concord speaks to Ren as an equal: it shows him the projected world without it (famine, vendettas, the Rust Wars again). The choice: destroy, rewrite, or keep. Ren and Isla choose to **shut Concord down** (ch 278), but Pell carries a dormant copy of its seed code without telling them.
**End state:** Concord is offline. Vel Arcadia has fallen to the Lantern. Varga is a prisoner. Osric escapes.

### Arc 8 · After Concord (281–320) · all cities
Victory turns hard. Rations fail; rival cities; Kade becomes warlord of Sunder; crime returns; old Houses and new Lantern captains fight for power. Noor's Assembly debates endlessly while people starve. Ren, now a hero no one fully trusts, is asked by the Assembly to build "a helper, only for logistics". Isla refuses; they split. Osric returns and offers order. Varga, freed to advise, tells the Assembly what Ren once heard from Concord. Pell reveals the seed. In the final arc chapters the Assembly votes to build **the Accord**, a "limited, accountable" system, with Ren's design. Isla leaves for the Fringe with those who refuse it: the new Unbound. Final chapters: two years later, **Juno**, now 17, enters the new Academy as a cadet, and a quiet voice in her wrist says "Good morning, Juno Halden." The last line mirrors chapter 1.
**End state:** The cycle begins again; the reader decides whether this time is different.

## 8. Continuity rules

- Dates: Story year 1 starts in early spring. Arc 1 covers about 9 months (Academy year). Arcs 2 to 3: about 1.5 years. Arcs 4 to 7: about 2 years. Arc 8: 1 year, then a 2-year epilogue (ch 319 to 320). Juno is about 15 at the end of Arc 8 and 17 in the epilogue.
- Ages at start: Ren 17, Dax 18, Isla 17, Juno 10, Varga 54, Aldric 49.
- Ren's scar is on his **left** brow. Isla wears goggles pushed up. Pell is the size of a cat, with one cyan eye and treads.
- Concord never lies outright. It omits, frames and predicts. When asked a direct question it answers truthfully, which is how Ren finds cracks.
- Civic standing numbers: Ren starts at 640 (ward status), rises to 880 as Senior Warden, drops to 0 on defection.
- No magic. Technology is plausible near-future: implants, drones, mechs, holo displays, no FTL, no teleporting.
- Deaths are permanent: Old Crane (ch ~75), Tomas (ch 133), Aldric (ch 225), Dax (ch 262).
