"""Synthetic tests for build_shop_stock.py: no game data."""
import struct, unittest
from build_shop_stock import compare, goods, kind_gates, reset_types, shelves, talk_sales
from romfs import FormatError
from romfs_extract import murmur3

A = 'Work/Actor/{}.engine__actor__ActorParam.gyml'.format
POUCH = {'Shop_A': {'BuyingPrice': 80}, 'Shop_B': {}}
SHOP = {'GoodsList': [
    {'Actor': A('Shop_A'), 'PriceOffset': -10, 'StockNum': -1, 'ConditionalPriceOffsetList': [{'GameDataFlag': 'Gate', 'PriceOffset': -20}]},
    {'Actor': A('Shop_B'), 'StockNum': 1, 'Release': {'IsCheckReleaseGameData': True, 'ReleaseGameData': 'Open', 'IsCheckSoldOutGameData': False, 'SoldOutGameData': 'Ignored'}},
    {'Actor': A('Shop_A'), 'Release': {'IsCheckSoldOutGameData': True, 'SoldOutGameData': 'Later'}}]}
KEEPER = 2**64 - 3


def scene(second=None):
    return {'Actors': [
        {'Gyaml': 'Npc', 'Hash': KEEPER, 'Presence': {'FlagName': 'Early', 'IsNegation': True}, 'Links': [{'Name': 'ForSale', 'Dst': d} for d in (11, 12, 13)] + [{'Name': 'Reference', 'Dst': 11}]},
        {'Gyaml': 'Shop_A', 'Hash': 11}, second or {'Gyaml': 'Shop_B', 'Hash': 12, 'Dynamic': {'ShopItemIndex': 1}},
        {'Gyaml': 'Shop_A', 'Hash': 13, 'Dynamic': {'ShopItemIndex': 2}, 'Presence': {'FlagName': 'Seen'}}]}


def join(**more):
    return shelves('Banc/X', scene(**more), {'Npc': 'Work/P/Npc_Shop.x.gyml'}, {'Work/P/Npc_Shop.x.gyml': goods(SHOP, POUCH)})


class ShopStock(unittest.TestCase):
    def test_price_offset_and_discount(self):
        g = goods(SHOP, POUCH)[0]
        self.assertEqual((g['basePrice'], g['offset'], g['price']), (80, -10, 70))
        self.assertEqual(g['discounts'], [{'flag': 'Gate', 'offset': -20, 'price': 50}])

    def test_missing_is_null_not_zero(self):
        g = goods(SHOP, POUCH)
        self.assertEqual((g[1]['basePrice'], g[1]['price'], g[1]['stock'], g[2]['stock']), (None, None, 1, None))

    def test_flags_only_when_checked(self):
        g = goods(SHOP, POUCH)
        self.assertEqual((g[1]['releaseFlag'], g[1]['soldOutFlag'], g[2]['releaseFlag'], g[2]['soldOutFlag']), ('Open', None, None, 'Later'))

    def test_join_keeps_ids_variants_and_counter(self):
        owners, rows, problems = join()
        self.assertEqual(problems, []); self.assertEqual([r['id'] for r in rows], ['11', '12', '13'])
        self.assertEqual(owners[0], {'file': 'Banc/X', 'id': str(KEEPER), 'actor': 'Npc', 'params': 'Npc_Shop', 'presence': {'flag': 'Early', 'mustBe': False}, 'shelves': 3})
        self.assertEqual((rows[1]['counter'], rows[1]['counterHash']), ('Shop_SoldNum.Npc.1', murmur3('Shop_SoldNum.Npc.1')))
        self.assertEqual(rows[2]['presence'], {'flag': 'Seen', 'mustBe': True})

    def test_wrong_item_on_shelf_is_a_problem(self):
        _, rows, problems = join(second={'Gyaml': 'Shop_C', 'Hash': 12, 'Dynamic': {'ShopItemIndex': 1}})
        self.assertEqual((len(rows), problems), (2, ['Banc/X Npc 1']))

    def test_unlisted_shelf_is_a_problem(self):
        _, _, problems = join(second={'Gyaml': 'Shop_B', 'Hash': 12, 'Dynamic': {'ShopItemIndex': 9}})
        self.assertEqual(problems, ['Banc/X Npc 1', 'Banc/X Npc unlisted 9'])

    def test_kind_gates_skip_the_general_check(self):
        flow = {'entries': {'SelectItem_CheckAvailable': 0}, 'events': [
            {'type': 'switch', 'call': 'EventQueryCheckShopSelectItemName', 'params': {}, 'cases': [[0, 1], [2, 2], [9, 2]]},
            {'type': 'switch', 'call': 'EventQueryCheckBuyResult', 'params': {}, 'cases': []},
            {'type': 'switch', 'call': 'EventQueryIsGameDataBool', 'params': {'GameDataName': 'Bag'}, 'cases': []}]}
        self.assertEqual([(g['kind'], g['items'], g['flag']) for g in kind_gates(flow)], [(2, 'Deku Seeds', 'Bag'), (9, None, 'Bag')])

    def test_talk_sales_match_the_offered_item(self):
        call = lambda entry, **p: {'type': 'subflow', 'flow': '', 'entry': entry, 'next': 0xffff, 'params': p}
        ask = {'type': 'switch', 'call': 'EventQueryIsGameDataString64', 'params': {'Value': 'Shop_A'}, 'cases': [[0, 1], [1, 2]]}
        flow = {'entries': {'Talk': 0}, 'events': [ask, call('Buy', Actor='Shop_A', Price=30), call('Buy', Price={'argument': 'Price'}), call('AfterPaymentTalk', Price=5)]}
        self.assertEqual(talk_sales('Npc', flow), [{'chart': 'Npc', 'from': ['Talk'], 'calls': 'Buy', 'item': 'Shop_A', 'offer': 'Shop_A', 'price': 30}])

    def test_reset_types(self):
        b = bytearray(0x40) + struct.pack('<II', 0x48, 0x58) + struct.pack('<IhhIi', 0, -1, 0, 0, 1) + b'ResetType\0'
        b[:6] = b'AIB \x08\x04'; struct.pack_into('<I', b, 0x24, 0x58); struct.pack_into('<I', b, 0x34, 0x40)
        self.assertEqual(reset_types(bytes(b)), [1])
        with self.assertRaises(FormatError): reset_types(b'AIB \x07\x04' + bytes(80))

    def test_compare_reports_null_against_zero(self):
        rows = join()[1]
        slot = lambda r, **o: {'file': r['file'], 'owner_id': r['ownerId'], 'owner': 'Npc', 'index': r['index'], 'id': r['id'], 'vanilla_item': r['item'], 'price': r['price'], **o}
        claw = {'slot': [slot(rows[0]), slot(rows[1], price=0), slot(rows[2], index=7)]}
        rr = {'slots': [{'actor': 'Shop_A', 'price': 71, 'counters': ['Shop_SoldNum.Npc.0']}]}
        c = compare(rows, claw, rr)
        self.assertEqual([(d['field'], d['here'], d['there']) for d in c['clawshot']['differences']], [('price', None, 0), ('shelf', None, 'Npc')])
        self.assertEqual([(d['field'], d['here'], d['there']) for d in c['ootrr']['differences']], [('price', 70, 71)])
        self.assertEqual(c['ootrr']['countersNotCovered'], ['Shop_SoldNum.Npc.1', 'Shop_SoldNum.Npc.2'])


if __name__ == '__main__':
    unittest.main()
