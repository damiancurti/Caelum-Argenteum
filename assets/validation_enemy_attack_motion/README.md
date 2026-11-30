# Enemy attack motion (#961)

Run `python assets/validation_enemy_attack_motion/show.py --game <standalone.ipk3>` to open the closed review room. Left/right changes the subject, up/down changes the attack and Space replays it. Each demonstration repeats after five seconds. `--actor 1..91` selects a starting entry. The camera starts at Mandinga. The stage uses a private configuration and saves directory.

The first 58 entries follow the numbered folklore catalogue, including Mandinga and Zupay. Entry 59 is the giant rat. The next 13 show the four house residents, four freed prisoners, port guard, two bandits, subcaptain and port commander. Entries 73?77 show the ordinary and prologue bulls, summoned Zupay, hunt guardian and Tarot automaton. The final 14 show male and female Moon clones in all seven appearances. Their attack switch cycles through fists, a cast from a statuette and a sword. A carbine-equipped bandit fires its gun. The test room supplies a lifetime for the two Zupay variants normally owned by an encounter.

The separate ground-slam and throw tracks remain active for Zupay and its descendants. The bulls use the existing horn preparation, distance-driven charge and gore. The automaton uses the six mace poses tied to attack progress. Palomo in the hunt captures players by proximity. The riding horse, passive stress actors and cartography wildlife have no combat attack of their own.

`python -B assets/generators/generate_enemy_attack_motion.py --check` reproduces all 58 MD3 exports. The export manifest links each mesh to its owned source. The existing skin shader paths, surface partitions and equipment weights are retained. Mandinga and the 56 distinct folklore meshes each have two eight-sample takes. The rat has an eight-sample bite.

`python -B assets/validation_enemy_attack_motion/check.py <candidate.ipk3> <scratch> --compare-original <previous.ipk3>` runs six silent GZDoom sessions. The previous release must be the independent 5.18.30 prologue or a compatible release with the same combat rules. Use `--development` to layer changed attack sources onto that earlier release. The test checks contact tic, cycle end, projectiles and damage for every controller and reopens a previous-release save during both windups. `show.py --game <candidate.ipk3> --verify` visits all entries and exercises the clone's equipped casting and sword cycles. The JSON records the results. The two image rows show Mandinga at samples 0, 2, 4 and 6 of each take.

Author review of the visual result remains pending.
