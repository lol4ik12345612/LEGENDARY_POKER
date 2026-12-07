"""20 tests for LEGENDARY_POKER. Put this file in the project root.
Run: python -m unittest -v test_poker
No pygame or graphical interface is required for these tests.
"""
import unittest
from unittest.mock import patch

from card import Card
from deck import Deck
from dealer import Dealer
from hand_evaluator import HandEvaluator
from player import Player, BotPlayer
from poker_game import PokerGame


def cards(text):
    suits = {'S': 'spades', 'H': 'hearts', 'D': 'diamonds', 'C': 'clubs'}
    ranks = {'A': 14, 'K': 13, 'Q': 12, 'J': 11}
    return [Card(suits[token[-1]], ranks[token[:-1]] if token[:-1] in ranks
                 else int(token[:-1])) for token in text.split()]


class TestPoker(unittest.TestCase):
    def test_01_card_key(self):
        """Correct asset key for the ace of spades."""
        self.assertEqual(Card('spades', 14).image_key(), 'a_of_spades')

    def test_02_invalid_card(self):
        """Reject invalid ranks and suits."""
        for suit, rank in [('stars', 14), ('clubs', 15), ('clubs', 1)]:
            with self.subTest(suit=suit, rank=rank):
                with self.assertRaises(ValueError):
                    Card(suit, rank)

    def test_03_unique_deck(self):
        """52 different cards, 13 of each suit."""
        d = Deck()
        self.assertEqual(d.cards_left, 52)
        dealt = d.deal(52)
        self.assertEqual(len(set(dealt)), 52)
        for suit in ('spades', 'hearts', 'diamonds', 'clubs'):
            self.assertEqual(sum(c.suit == suit for c in dealt), 13)

    def test_04_deal_removes_cards(self):
        """A dealt card cannot be dealt a second time."""
        d = Deck()
        first = d.deal(2)
        self.assertEqual(d.cards_left, 50)
        self.assertEqual(len(first), 2)
        self.assertTrue(set(first).isdisjoint(d.deal(50)))

    def test_05_invalid_deal(self):
        """Invalid counts leave the deck unchanged."""
        d = Deck()
        for count in (0, -1, 53):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    d.deal(count)
                self.assertEqual(d.cards_left, 52)

    def test_06_empty_and_reset(self):
        """Empty deck raises an error; reset restores it."""
        d = Deck()
        d.deal(52)
        with self.assertRaises(ValueError):
            d.deal()
        d.reset()
        self.assertEqual(d.cards_left, 52)
        self.assertEqual(len(set(d.deal(52))), 52)

    def test_07_dealer_board_and_burn(self):
        """Six players, five board cards and three burned cards."""
        dealer = Dealer()
        players = [Player(str(i), 100) for i in range(6)]
        dealer.deal_hole_cards(players)
        self.assertTrue(all(len(p.hand) == 2 for p in players))
        self.assertEqual(dealer.deck.cards_left, 40)
        board = dealer.deal_flop()
        self.assertEqual((len(board), dealer.deck.cards_left), (3, 36))
        board += dealer.deal_turn_or_river()
        self.assertEqual((len(board), dealer.deck.cards_left), (4, 34))
        board += dealer.deal_turn_or_river()
        self.assertEqual((len(board), dealer.deck.cards_left), (5, 32))
        self.assertEqual(len(set(board + [c for p in players for c in p.hand])), 17)

    def test_08_skip_empty_player(self):
        """A player with no chips receives no cards."""
        d = Dealer()
        a, b = Player('A', 100), Player('B', 0)
        d.deal_hole_cards([a, b])
        self.assertEqual((len(a.hand), len(b.hand), d.deck.cards_left), (2, 0, 50))

    def test_09_all_hand_categories(self):
        """Ten poker hand categories with independently specified scores."""
        cases = [
            ('AS KD 9H 5C 2D', (0, 14, 13, 9, 5, 2)),
            ('AS AD KH 9C 2D', (1, 14, 13, 9, 2)),
            ('AS AD KH KC 2D', (2, 14, 13, 2)),
            ('AS AD AH KC 2D', (3, 14, 13, 2)),
            ('2S 3D 4H 5C 6D', (4, 6)),
            ('AS JS 9S 5S 2S', (5, 14, 11, 9, 5, 2)),
            ('AS AD AH KC KD', (6, 14, 13)),
            ('AS AD AH AC KD', (7, 14, 13)),
            ('5S 6S 7S 8S 9S', (8, 9)),
            ('10S JS QS KS AS', (9, 14)),
        ]
        for hand, expected in cases:
            with self.subTest(hand=hand):
                result = HandEvaluator.evaluate(cards(hand))
                self.assertEqual(result.score, expected)
                self.assertEqual(len(result.cards), 5)

    def test_10_wheel_straight(self):
        """Ace is low in A-2-3-4-5."""
        result = HandEvaluator.evaluate(cards('AS 2D 3H 4C 5D'))
        self.assertEqual(result.score, (4, 5))

    def test_11_best_straight(self):
        """Select the higher straight from seven cards."""
        result = HandEvaluator.evaluate(cards('AS 2D 3H 4C 5D 6S 7H'))
        self.assertEqual(result.score, (4, 7))

    def test_12_pair_kicker(self):
        """Equal pairs are compared by kickers, not by suit."""
        a = HandEvaluator.evaluate(cards('AS AD KH 9C 2D'))
        b = HandEvaluator.evaluate(cards('AH AC QH 9D 2S'))
        self.assertGreater(a, b)

    def test_13_two_triples(self):
        """Two triples form the best full house."""
        result = HandEvaluator.evaluate(cards('AS AD AH KS KD KH 2C'))
        self.assertEqual(result.score, (6, 14, 13))

    def test_14_player_bet(self):
        """Bet changes stack and both contribution counters."""
        p = Player('A', 100)
        self.assertEqual(p.bet(20), 20)
        self.assertEqual((p.chips, p.current_bet, p.total_contribution), (80, 20, 20))

    def test_15_call_difference(self):
        """A call adds only the missing amount."""
        p = Player('A', 100)
        p.bet(10)
        self.assertEqual(p.call(30), 20)
        self.assertEqual((p.chips, p.current_bet, p.total_contribution), (70, 30, 30))

    def test_16_all_in_limit(self):
        """An oversized bet cannot produce negative chips."""
        p = Player('A', 100)
        self.assertEqual(p.bet(120), 100)
        self.assertEqual(p.chips, 0)
        self.assertTrue(p.all_in)
        self.assertFalse(p.can_act)

    def test_17_bot_fold(self):
        """A controlled weak-hand decision is reproducible."""
        bot = BotPlayer('Bot', 100)
        state = {'current_bet': 20, 'min_raise': 20, 'community_cards': (),
                 'big_blind': 20, 'pot': 30, 'stage': 'preflop'}
        with patch.object(bot, '_estimate_strength', return_value=0.2), \
             patch('player.random.random', return_value=0.5):
            self.assertEqual(bot.make_decision(state).action, 'fold')

    def test_18_initial_game(self):
        """Initial game has two blinds and conserves chips."""
        g = PokerGame(3, 1000)
        self.assertEqual(g.stage, 'preflop')
        self.assertEqual(g.pot, 30)
        self.assertEqual(len(g.community_cards), 0)
        self.assertTrue(all(len(p.hand) == 2 for p in g.players))
        self.assertEqual(sum(p.chips for p in g.players) + g.pot, 3000)

    def test_19_invalid_raise_preserves_turn(self):
        """Regression: invalid target must not advance the turn (DEF-02)."""
        g = PokerGame(3, 1000)
        actor = g.active_player
        before = (g.current_player_index, g.stage, g.pot, actor.chips)
        g.apply_action(actor, 'bet', 1)
        after = (g.current_player_index, g.stage, g.pot, actor.chips)
        self.assertEqual(after, before)

    def test_20_zero_contribution_contender(self):
        """Regression: a live player who has not paid is not folded (DEF-03)."""
        g = PokerGame(3, 1000)
        # Initial dealer has not paid; small blind folds in a controlled state.
        g.players[1].fold()
        self.assertEqual(g.players[0].total_contribution, 0)
        self.assertFalse(g.players[0].folded)
        self.assertFalse(g._only_one_player_not_folded())


if __name__ == '__main__':
    unittest.main(verbosity=2)
