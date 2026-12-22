"""Synthetic tests for build_npc_quests.py: no game data."""
import unittest
import build_event_graph as graph
import build_npc_quests as npc
import evfl

NONE = evfl.NONE


def action(call, next=NONE, actor='A', **params): return {'type': 'action', 'call': call, 'actor': actor, 'params': params, 'next': next}
def switch(call, *cases, actor='A', **params): return {'type': 'switch', 'call': call, 'actor': actor, 'params': params, 'cases': [[i, to] for i, to in enumerate(cases)]}
def sub(flow, entry, next=NONE, **params): return {'type': 'subflow', 'flow': flow, 'entry': entry, 'params': params, 'next': next}
def progress(step, next=NONE): return action('EventExecuteProgressChallengeStep', next, ChallengeName='Work/Challenge/Trade.x.gyml', StepName=step)


# Asks once. Yes: takes the egg, gives a mask and ends the quest. No: a flag. The third answer asks again.
TRADE = {'name': 'Trade', 'actors': [], 'entries': {'Talk': 0}, 'events': [
    action('EventTriggerExcludeNextTalkChoice', 1, ChoiceExcludeGameData1='Sold', IsInvertGameData1=False, ChoiceExcludeGameData2='HasEgg', IsInvertGameData2=True, ChoiceExcludeGameData3=''),
    action('EventTalk', 2, MessageId='EventFlowMsg/Trade:Talk_01'),
    switch('EventQueryTalkChoice3', 3, 6, 1),
    action('EventTriggerAddOrRemovePouchContent', 4, Actor='Item_Egg', Num=-1),
    sub('Give', 'Any', 5, ActorName='Item_Mask'),
    progress('Complete'),
    action('EventTriggerSetGameDataBool', GameDataName='Refused', Value=True)]}
GIVE = {'name': 'Give', 'actors': [], 'entries': {'Any': 0}, 'events': [action('EventTriggerAddOrRemovePouchContent', Actor={'argument': 'ActorName'}, Num=1)]}


class Keys:
    type = {}
    def kind(self, name): return None


def parts(*flows):
    return graph.Graph(Keys(), {}, {'Trade': {}}), npc.Charts({f['name']: f for f in flows})


class Schedules(unittest.TestCase):
    ALWAYS, FREE = npc.murmur3('Always'), npc.murmur3('Free')

    def test_missing_time_and_action_stay_unknown(self):
        b = npc.block({'ActionSchedule': [{'ActionTimeDivision': self.ALWAYS}, {'ActionTimeDivision': 5, 'StartTime': 7, 'StartTime_Minutes': 5}, {'StartTime': 0}]})
        self.assertEqual(b['slots'], [{'from': None, 'division': 'Always', 'action': None}, {'from': '07:05', 'division': '0x00000005', 'action': None}, {'from': '00:00', 'division': None, 'action': None}])

    def test_no_list_is_not_an_empty_list(self):
        self.assertIsNone(npc.block({})['slots']); self.assertEqual(npc.block({'ActionSchedule': []})['slots'], [])

    def test_kinds(self):
        slot = lambda h: {'ActionTimeDivision': self.FREE, 'StartTime': h}
        s = lambda default, *more: npc.schedule_kind(npc.schedule({'DefaultSchedule': default, 'ConditionalSchedule': list(more)}))
        talk = {'EventEntry': [{'$type': 'game__aischedule__OnPlayerTalk', 'EventName': 'Work/Event/E.x.gyml'}]}
        self.assertEqual(s({'ActionSchedule': [slot(6), slot(20)]}), 'timed')
        self.assertEqual(s({'ActionSchedule': [slot(6)]}, {'ConditionFlag': 'F'}), 'conditional')
        self.assertEqual((s({'ActionSchedule': [slot(6)]}), s(talk), s({})), ('fixed', 'talkOnly', 'empty'))

    def test_reversed_condition_and_events(self):
        s = npc.schedule({'ConditionalSchedule': [{'ConditionFlag': 'F', 'IsReverseCondition': True, 'EventEntry': [{'$type': 'game__aischedule__OnNearPlayer', 'EventName': 'Work/Event/N.x.gyml'}]}]})
        self.assertEqual((s['conditional'][0]['mustBe'], s['conditional'][0]['events']), (False, {'near': ['N']}))

    def test_order(self):
        steps = {'Q': ['Ready', 'One', 'Two']}
        after = {n: {'node': 'quest:Q', 'op': '>=', 'value': n} for n in ('One', 'Two')}
        run = lambda *flags: npc.order_test({'S': {'conditional': [{'flag': f, 'mustBe': True} for f in flags]}}, after, steps)['counts']
        self.assertEqual(run('One', 'Two'), {'laterIsNarrower': 1}); self.assertEqual(run('Two', 'One'), {'earlierIsNarrower': 1})
        self.assertEqual(run('One', 'Other'), {'overlap': 1})


class Placements(unittest.TestCase):
    def test_age_comes_from_the_scene_name_only(self):
        self.assertEqual([npc.age_of(x) for x in ('Town_Child_Static', 'Town_Adult_Alternative_Static', 'Cave_Static')], [('child', False), ('adult', True), (None, False)])

    def test_ids_presence_anchors_and_master_quest(self):
        big = 2 ** 64 - 3
        root = {'Actors': [{'Gyaml': 'Npc_A', 'Hash': big, 'Translate': [1, 2, 3], 'Presence': {'FlagName': 'Gone', 'IsNegation': True}, 'Links': [{'Dst': 7}, {'Dst': 99}]}, {'Gyaml': 'AnchorAction1', 'Hash': 7}]}
        rows, excluded = npc.placed_npcs([('Town_Child_Static', root), ('Town_MQ_Static', root)], lambda n: n.startswith('Npc_'))
        self.assertEqual((len(rows), excluded), (1, 1))
        r = rows[0][1]
        self.assertEqual((r['id'], r['presence'], r['anchors']), (str(big), {'flag': 'Gone', 'mustBe': False}, {'Action1': 1}))
        s = npc.schedule({'DefaultSchedule': {'ActionSchedule': [{'ActionType': npc.murmur3(a)} for a in ('Action1', 'Action10', 'Action2', 'Wander1')]}})
        self.assertEqual(npc.missing_anchors(s, r['anchors']), ['Action2', 'Action10'])

    def test_static_presence_is_not_a_schedule(self):
        c = npc.presence_class
        self.assertEqual([c([1], True, 'timed'), c([1], True, 'empty'), c([1], False, None), c([], True, 'fixed'), c([], False, None)], ['scheduled', 'staticOnly', 'staticOnly', 'scheduleOnly', 'neither'])


class Branches(unittest.TestCase):
    def answers(self):
        (c,) = npc.choices(*parts(TRADE, GIVE), 'Trade')
        return c, {a['answer']: a for a in c['answers']}

    def test_each_answer_keeps_its_own_outcome(self):
        c, a = self.answers()
        self.assertEqual(c['messages'], ['EventFlowMsg/Trade:Talk_01'])
        self.assertEqual([(e['do'], e['what'], e.get('amount')) for e in a[0]['effects']], [('item', 'Item_Egg', -1), ('item', 'Item_Mask', 1), ('quest', 'Trade/Complete', None)])
        self.assertEqual(a[0]['effects'][1]['via'], 'Give/Any')
        self.assertEqual(a[1]['effects'], [{'do': 'set', 'what': 'flag:Refused', 'value': True}])

    def test_asking_again_gives_nothing(self): self.assertEqual(self.answers()[1][2]['effects'], [])

    def test_unavailable_answers(self):
        a = self.answers()[1]
        self.assertEqual(a[0]['hidden'], [{'flag': 'Sold', 'hiddenWhen': True}]); self.assertEqual(a[1]['hidden'], [{'flag': 'HasEgg', 'hiddenWhen': False}]); self.assertNotIn('hidden', a[2])

    def test_unknown_argument_stays_unknown(self):
        g, charts = parts({**TRADE, 'events': [*TRADE['events'][:4], sub('Give', 'Any', 5), *TRADE['events'][5:]]}, GIVE)
        gift = npc.choices(g, charts, 'Trade')[0]['answers'][0]['effects'][1]
        self.assertIsNone(gift['what']); self.assertIn('ActorName', gift['unknown'])


    def test_a_number_is_not_turned_into_a_name(self):
        self.assertEqual(npc.shown(('bottle', 10, 1)), {'do': 'bottle', 'what': None, 'unknown': 'the file gives the number 10 here, not a name', 'amount': 1})


class Quests(unittest.TestCase):
    TABLE = [{'__RowId': 'Work/Challenge/Trade.x.gyml', 'DependFlagName': 'Open', 'Steps': [{'Name': 'Ready', 'Participants': [{'ActorName': 'Work/Actor/Npc_A.x.gyml', 'Schedule': 'Work/S/Busy.x.gyml', 'InstanceName': ''}]}, {'Name': 'Lost'}]}]

    def test_branching_quest(self):
        (q,) = npc.quest_rows(self.TABLE, npc.quest_moves(*parts(TRADE, GIVE)), {})
        by = {s['step']: s for s in q['steps']}
        self.assertEqual((q['needsFlag'], q['waysToComplete'], q['choiceDecides']), ('Open', 1, ['Complete']))
        self.assertEqual(by['Ready']['schedules'], [{'actor': 'Npc_A', 'schedule': 'Busy'}])
        self.assertEqual([x['what'] for x in by['Complete']['movedBy'][0]['sameWay']], ['Item_Egg', 'Item_Mask'])
        self.assertEqual(by['Complete']['movedBy'][0]['when'], {'query': 'EventQueryTalkChoice3', 'of': 'A', 'is': [0], 'step': 2})
        self.assertTrue(by['Complete']['notInStepList'])

    def test_unreached_step_says_so(self):
        (q,) = npc.quest_rows(self.TABLE, {}, {})
        self.assertEqual([('unknown' in s, s['movedBy']) for s in q['steps']], [(True, []), (True, [])]); self.assertEqual(q['waysToComplete'], 0)


if __name__ == '__main__': unittest.main()
