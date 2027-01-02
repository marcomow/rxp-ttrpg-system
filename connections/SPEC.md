# How the modules work together

Each module keeps its own promises; this page says what happens between them. Every line is one sentence and one test with that name, in `tests/<module>_<module>.rs`. A line without a test, or a test without a line, is an error.

Lines marked * are choices the simulator makes that the rules don't state yet.

## Entities and Time

- `zero_is_checked_before_recovery`: whoever lands at zero everywhere is out, whatever it would have recovered.
- `whoever_is_out_lands_nothing_more`: an action still on its way is gone with its owner.
- `initiative_decides_who_lands_first`: on the same tick, more Resources land first, and the later action lands with what is left.

## Interactions and Time

- `a_hit_drains_the_waiting_effort_first`: what is hit in flight lands with what is left, and without recovery for the part that was lost.
- `an_action_drained_to_nothing_fails`: it costs nothing more and teaches nothing more.
- `each_interaction_waits_its_own_time`: give once, destroy and reveal twice, take four times the base time.
- `effort_leaves_the_pool_only_on_landing`: until then it can be hit, and nothing else changes.
- `a_trade_lands_when_the_slower_side_is_ready`: both gives on the same tick.

## Interactions and Knowledge

- `working_on_the_unknown_only_reveals_it`: taking or destroying something of unknown type is a reveal, and the target loses nothing.
- `a_reveal_has_to_reach_the_level`: its effect, types included, is held against the level and not against the Resources.
- `a_reveal_costs_like_any_action`: the effort is spent and recovery comes back.

## Interactions and Growth

- `only_what_leaves_the_world_teaches`: lost is effort not recovered plus what others destroyed; what is taken or given teaches nothing.
- `all_the_xp_there_is_was_once_a_resource`: whatever anybody does, for as long as nobody is out, Resources and losses together stay what they were at the start.

## Growth and Knowledge

- `growing_makes_you_harder_to_read`: a step in recovery or speed raises the level a reveal has to reach.

## Interactions and World

- `you_only_reach_who_is_there`: an action lands on nobody who has left.
- `running_away_costs_one_last_hit`: the first one that was already on its way and lands before you arrive. The next ones miss, and so do gifts.*
- `friends_are_never_destroyed`: destroying what somebody of your own side holds fails.*

## Knowledge and World

- `arriving_shows_what_is_there_both_ways`: you see the others, and they see you.

## Time and World

- `travelling_takes_the_length_of_the_road`: you are nowhere else until you arrive.
- `zoomed_out_people_repeat_their_order`: in a setting with a coarser clock an order to destroy is repeated until the next step.*

## Campaign and Entities

- `a_target_is_met_the_moment_the_resources_say_so`: and opens the next one on the spot.
- `a_target_that_had_to_live_and_is_out_is_lost`: nobody comes back from zero.*

## Campaign and World

- `sources_run_out`: a bed gives what it holds and never more.
- `neutral_never_strikes_first_and_defends_itself`: in whole games, a neutral one only works against whoever worked against it.
- `thanks_come_only_after_the_target`: a giver that waits for a target gives nothing before.
