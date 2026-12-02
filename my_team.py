# my_team.py
# ---------------
# Licensing Information: Please do not distribute or publish solutions to this
# project. You are free to use and extend these projects for educational
# purposes. The Pacman AI projects were developed at UC Berkeley, primarily by
# John DeNero (denero@cs.berkeley.edu) and Dan Klein (klein@cs.berkeley.edu).
# For more info, see http://inst.eecs.berkeley.edu/~cs188/sp09/pacman.html

import random
import contest.util as util
import search

from contest.capture_agents import CaptureAgent
from contest.game import Directions
from contest.util import nearest_point


#################
# Team creation #
#################

def create_team(first_index, second_index, is_red,
                first='OffensiveMinimaxAgent', second='DefensiveAlphaBetaAgent', num_training=0):
    """
    This function should return a list of two agents that will form the
    team, initialized using firstIndex and secondIndex as their agent
    index numbers.  isRed is True if the red team is being created, and
    will be False if the blue team is being created.

    As a potentially helpful development aid, this function can take
    additional string-valued keyword arguments ("first" and "second" are
    such arguments in the case of this function), which will come from
    the --red_opts and --blue_opts command-line arguments to capture.py.
    For the nightly contest, however, your team will be created without
    any extra arguments, so you should make sure that the default
    behavior is what you want for the nightly contest.
    """
    return [eval(first)(first_index), eval(second)(second_index)]


##########
# Agents #
##########

class ReflexCaptureAgent(CaptureAgent):
    """
    A base class for reflex agents that choose score-maximizing actions
    """

    def __init__(self, index, time_for_computing=.1):
        super().__init__(index, time_for_computing)
        self.start = None

    def register_initial_state(self, game_state):
        self.start = game_state.get_agent_position(self.index)
        CaptureAgent.register_initial_state(self, game_state)

    def choose_action(self, game_state):
        """
        Picks among the actions with the highest Q(s,a).
        """
        actions = game_state.get_legal_actions(self.index)

        # You can profile your evaluation time by uncommenting these lines
        # start = time.time()
        values = [self.evaluate(game_state, a) for a in actions]
        # print 'eval time for agent %d: %.4f' % (self.index, time.time() - start)

        max_value = max(values)
        best_actions = [a for a, v in zip(actions, values) if v == max_value]

        food_left = len(self.get_food(game_state).as_list())

        if food_left <= 2:
            best_dist = 9999
            best_action = None
            for action in actions:
                successor = self.get_successor(game_state, action)
                pos2 = successor.get_agent_position(self.index)
                dist = self.get_maze_distance(self.start, pos2)
                if dist < best_dist:
                    best_action = action
                    best_dist = dist
            return best_action

        return random.choice(best_actions)

    def get_successor(self, game_state, action):
        """
        Finds the next successor which is a grid position (location tuple).
        """
        successor = game_state.generate_successor(self.index, action)
        pos = successor.get_agent_state(self.index).get_position()
        if pos != nearest_point(pos):
            # Only half a grid position was covered
            return successor.generate_successor(self.index, action)
        else:
            return successor

    def evaluate(self, game_state, action):
        """
        Computes a linear combination of features and feature weights
        """
        features = self.get_features(game_state, action)
        weights = self.get_weights(game_state, action)
        return features * weights

    def get_features(self, game_state, action):
        """
        Returns a counter of features for the state
        """
        features = util.Counter()
        successor = self.get_successor(game_state, action)
        features['successor_score'] = self.get_score(successor)
        return features

    def get_weights(self, game_state, action):
        """
        Normally, weights do not depend on the game state.  They can be either
        a counter or a dictionary.
        """
        return {'successor_score': 1.0}


class OffensiveReflexAgent(ReflexCaptureAgent):
    """
  A reflex agent that seeks food. This is an agent
  we give you to get an idea of what an offensive agent might look like,
  but it is by no means the best or only way to build an offensive agent.
  """

    def get_features(self, game_state, action):
        features = util.Counter()
        successor = self.get_successor(game_state, action)
        food_list = self.get_food(successor).as_list()
        features['successor_score'] = -len(food_list)  # self.getScore(successor)

        # Compute distance to the nearest food

        if len(food_list) > 0:  # This should always be True,  but better safe than sorry
            my_pos = successor.get_agent_state(self.index).get_position()
            min_distance = min([self.get_maze_distance(my_pos, food) for food in food_list])
            features['distance_to_food'] = min_distance
        return features

    def get_weights(self, game_state, action):
        return {'successor_score': 100, 'distance_to_food': -1}


class DefensiveReflexAgent(ReflexCaptureAgent):
    """
    A reflex agent that keeps its side Pacman-free. Again,
    this is to give you an idea of what a defensive agent
    could be like.  It is not the best or only way to make
    such an agent.
    """

    def get_features(self, game_state, action):
        features = util.Counter()
        successor = self.get_successor(game_state, action)

        my_state = successor.get_agent_state(self.index)
        my_pos = my_state.get_position()

        # Computes whether we're on defense (1) or offense (0)
        features['on_defense'] = 1
        if my_state.is_pacman: features['on_defense'] = 0

        # Computes distance to invaders we can see
        enemies = [successor.get_agent_state(i) for i in self.get_opponents(successor)]
        invaders = [a for a in enemies if a.is_pacman and a.get_position() is not None]
        features['num_invaders'] = len(invaders)
        if len(invaders) > 0:
            dists = [self.get_maze_distance(my_pos, a.get_position()) for a in invaders]
            features['invader_distance'] = min(dists)

        if action == Directions.STOP: features['stop'] = 1
        rev = Directions.REVERSE[game_state.get_agent_state(self.index).configuration.direction]
        if action == rev: features['reverse'] = 1

        return features

    def get_weights(self, game_state, action):
        return {'num_invaders': -1000, 'on_defense': 100, 'invader_distance': -10, 'stop': -100, 'reverse': -2}




############ changes emma

##### From lab 1

class OffensiveAStarAgent(ReflexCaptureAgent):
    def register_initial_state(self, game_state):
        super().register_initial_state(game_state)
        width = game_state.data.layout.width
        height = game_state.data.layout.height
        border_x = (width // 2) - 1 if self.red else (width // 2)
        self.home_border = [
            (border_x, y) for y in range(height)
            if not game_state.has_wall(border_x, y)
        ]

    def a_star_heuristic(self, state, problem):
        if not problem.food:
            return 0
        return min(self.get_maze_distance(state, goal) for goal in problem.food)

    def choose_action(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        my_pos = nearest_point(game_state.get_agent_position(self.index))
        food_list = self.get_food(game_state).as_list()
        capsules = self.get_capsules(game_state)

        enemies = [game_state.get_agent_state(i) for i in self.get_opponents(game_state)]

        # Scared timers are visible globally even in fog of war
        scared_timers = [e.scared_timer for e in enemies if e.scared_timer > 0]
        any_scared = len(scared_timers) > 0
        min_scared = min(scared_timers) if any_scared else 0
        safely_scared = any_scared and min_scared > 3

        ghosts = []
        close_scared_ghosts = []

        for e in enemies:
            pos = e.get_position()
            if not e.is_pacman and pos is not None:
                g_pos = nearest_point(pos)
                dist = self.get_maze_distance(my_pos, g_pos)
                if e.scared_timer <= 1:
                    ghosts.append(g_pos)
                elif dist <= 3 and e.scared_timer > dist + 1:
                    close_scared_ghosts.append(g_pos)

        # Check remaining time (each agent gets ~1/4 of total timeleft turns)
        moves_left = game_state.data.timeleft // 4
        min_home_dist = min(self.get_maze_distance(my_pos, b) for b in self.home_border)
        running_out_of_time = my_state.num_carrying > 0 and moves_left <= min_home_dist + 4

        adjacent_food = [f for f in food_list if self.get_maze_distance(my_pos, f) == 1]
        closest_ghost = min((self.get_maze_distance(my_pos, g) for g in ghosts), default=float('inf'))

        # Prioritize capsules when ghosts are active and a capsule is nearby (<= 4, or <= 6 if pressured)
        capsule_range = 6 if closest_ghost <= 4 else 4
        nearby_capsules = [
            c for c in capsules
            if not safely_scared and self.get_maze_distance(my_pos, c) <= capsule_range
        ]

        # Carry up to 5 when ghosts are safely scared (up to 7 if safe adjacent food); 3 normally (up to 5)
        base_limit = 5 if safely_scared else 3
        max_exception_limit = 7 if safely_scared else 5

        # 1. Urgent end-of-game retreat if carrying at least 1 dot
        if running_out_of_time:
            goals = self.home_border
        # 2. Eat nearby scared ghost if safe to reach before timer expires
        elif close_scared_ghosts:
            goals = close_scared_ghosts
        # 3. Grab nearby power capsule when active defenders are on the map
        elif nearby_capsules:
            goals = nearby_capsules
        # 4. Base carry limit, with a safe greedy exception if food is 1 step away and ghosts > 5 tiles out
        elif my_state.num_carrying >= base_limit and len(food_list) > 2:
            if my_state.num_carrying < max_exception_limit and adjacent_food and closest_ghost > 5:
                goals = adjacent_food
            else:
                goals = self.home_border
        elif len(food_list) <= 2 or (my_state.num_carrying > 3 and any_scared and min_scared <= 3):
            goals = self.home_border
        else:
            goals = food_list

        problem = search.FoodSearchProblem(game_state, my_pos, goals, ghosts)
        path = search.a_star_search(problem, self.a_star_heuristic)

        if path:
            return path[0]

        return Directions.STOP


class DefensiveAStarAgent(ReflexCaptureAgent):

    def register_initial_state(self, game_state):
        super().register_initial_state(game_state)
        width = game_state.data.layout.width
        height = game_state.data.layout.height
        self.mid_y = height // 2
        border_x = (width // 2) - 1 if self.red else (width // 2)

        # Block enemy territory during normal patrolling
        enemy_xs = range(border_x + 1, width) if self.red else range(0, border_x)
        self.enemy_territory = {(x, y) for x in enemy_xs for y in range(height)}

        # Find open border crossings
        other_x = border_x + 1 if self.red else border_x - 1
        entrances = [
            (border_x, y) for y in range(height)
            if not game_state.has_wall(border_x, y)
            and not game_state.has_wall(other_x, y)
        ]
        if not entrances:
            entrances = [
                (border_x, y) for y in range(height)
                if not game_state.has_wall(border_x, y)
            ]

        # Pick ~4 evenly spaced patrol points along the border
        step = max(1, len(entrances) // 4)
        self.patrol_points = entrances[::step]
        self.patrol_idx = 0
        self.patrol_target = None

    def a_star_heuristic(self, state, problem):
        if not problem.food:
            return 0
        return min(self.get_maze_distance(state, goal) for goal in problem.food)

    def choose_action(self, game_state):
        my_pos = nearest_point(game_state.get_agent_position(self.index))
        opponents = self.get_opponents(game_state)
        enemies = [game_state.get_agent_state(i) for i in opponents]

        # 1. If an enemy Pacman is visible, allow crossing border walls to pursue
        visible = [
            nearest_point(e.get_position()) for e in enemies
            if e.is_pacman and e.get_position() is not None
        ]
        if visible:
            self.patrol_target = None
            goals = visible
            blocked = set()
        else:
            # 2. Stay strictly in own territory while patrolling
            if self.patrol_target is None or my_pos == self.patrol_target:
                self.patrol_idx = (self.patrol_idx + 1) % len(self.patrol_points)
                self.patrol_target = self.patrol_points[self.patrol_idx]
            goals = [self.patrol_target]
            blocked = self.enemy_territory

        problem = search.FoodSearchProblem(game_state, my_pos, goals, blocked=blocked)
        path = search.a_star_search(problem, self.a_star_heuristic)

        if path:
            return path[0]

        return Directions.STOP


    
##### From LAB 2 - a* with minimax & alphabeta when critic
 
class OffensiveMinimaxAgent(OffensiveAStarAgent):

    def __init__(self, index, time_for_computing=.1):
        super().__init__(index, time_for_computing)
        self.depth = 2

    def choose_action(self, game_state):
        my_pos = nearest_point(game_state.get_agent_position(self.index))

        nearby_ghosts = []
        for i in self.get_opponents(game_state):
            enemy = game_state.get_agent_state(i)
            if not enemy.is_pacman and enemy.get_position() is not None and enemy.scared_timer <= 1:
                if self.get_maze_distance(my_pos, nearest_point(enemy.get_position())) <= 3:
                    nearby_ghosts.append(i)

        if not nearby_ghosts:
            return super().choose_action(game_state)

        agents = [self.index] + nearby_ghosts
        max_score = float('-inf')
        move = None
        acciones = [a for a in game_state.get_legal_actions(self.index) if a != Directions.STOP]
        if not acciones:
            acciones = game_state.get_legal_actions(self.index)

        for a in acciones:
            juego = game_state.generate_successor(self.index, a)
            score = self.minimax(juego, piso=0, agent=1, agents=agents)

            if score > max_score:
                max_score = score
                move = a

        return move

    def minimax(self, game_state, piso, agent, agents):
        if game_state.is_over() or piso == self.depth:
            return self.evaluation_function(game_state)

        curr_agent = agents[agent]
        if game_state.get_agent_state(curr_agent).get_position() is None:
            return self.evaluation_function(game_state)

        acciones = game_state.get_legal_actions(curr_agent)
        if not acciones:
            return self.evaluation_function(game_state)

        num_agents = len(agents)

        if curr_agent == self.index:    # Pacman (MAX turn)
            final_value = float('-inf')
            for i in acciones:
                juego = game_state.generate_successor(curr_agent, i)
                if agent + 1 == num_agents:
                    value = self.minimax(juego, piso + 1, 0, agents)
                else:
                    value = self.minimax(juego, piso, agent + 1, agents)
                final_value = max(final_value, value)
        else:   # Ghosts (MIN turn)
            final_value = float('inf')
            for a in acciones:
                juego = game_state.generate_successor(curr_agent, a)
                if agent + 1 == num_agents:
                    value = self.minimax(juego, piso + 1, 0, agents)
                else:
                    value = self.minimax(juego, piso, agent + 1, agents)
                final_value = min(final_value, value)

        return final_value

    def evaluation_function(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        new_pos = nearest_point(my_state.get_position())
        new_food = self.get_food(game_state).as_list()
        capsules = self.get_capsules(game_state)

        if new_pos == self.start:
            return -9999

        enemies = [game_state.get_agent_state(i) for i in self.get_opponents(game_state)]
        scared_timers = [e.scared_timer for e in enemies if e.scared_timer > 0]
        any_scared = len(scared_timers) > 0
        min_scared = min(scared_timers) if any_scared else 0
        safely_scared = any_scared and min_scared > 3
        base_limit = 5 if safely_scared else 3

        # Check distances to active ghosts first
        min_active_ghost_dist = float('inf')
        ghost_penalty = 0
        scared_bonus = 0

        for enemy in enemies:
            ghost_pos = enemy.get_position()
            if ghost_pos is not None and not enemy.is_pacman:
                ghost_dist = self.get_maze_distance(new_pos, nearest_point(ghost_pos))
                if enemy.scared_timer <= 1:
                    min_active_ghost_dist = min(min_active_ghost_dist, ghost_dist)
                    if ghost_dist <= 1:
                        return -9999
                    elif ghost_dist == 2:
                        ghost_penalty += 120
                    elif ghost_dist == 3:
                        ghost_penalty += 40
                    else:
                        ghost_penalty += 10.0 / ghost_dist
                elif ghost_dist <= 3 and enemy.scared_timer > ghost_dist + 1:
                    scared_bonus += 30.0 / (ghost_dist + 1)

        # Keep carrying bonus modest during danger so Pacman doesn't dive into traps for 1 more dot
        score = self.get_score(game_state) * 200 + my_state.num_carrying * 15
        score -= ghost_penalty
        score += scared_bonus

        moves_left = game_state.data.timeleft // 4
        min_home = min(self.get_maze_distance(new_pos, b) for b in self.home_border)
        running_out_of_time = my_state.num_carrying > 0 and moves_left <= min_home + 4

        # Strong incentive to grab a capsule when being chased by active ghosts
        if capsules and not safely_scared:
            min_cap = min(self.get_maze_distance(new_pos, c) for c in capsules)
            score += 80.0 / (min_cap + 1)

        # If carrying any dot while chased (ghost <= 4), or hitting normal limits, prioritize escaping home!
        under_pressure_with_food = my_state.num_carrying > 0 and min_active_ghost_dist <= 4
        if (running_out_of_time
                or under_pressure_with_food
                or my_state.num_carrying >= base_limit
                or len(new_food) <= 2
                or (my_state.num_carrying > 3 and any_scared and min_scared <= 3)):
            score += 90.0 / (min_home + 1)
        elif new_food:
            min_food = min(self.get_maze_distance(new_pos, f) for f in new_food)
            score += 10.0 / (min_food + 1)

        # Penalize 1-exit dead ends when an active ghost is nearby
        if my_state.is_pacman and min_active_ghost_dist <= 4:
            exits = len([a for a in game_state.get_legal_actions(self.index) if a != Directions.STOP])
            if exits <= 1:
                score -= 150

        return score


class DefensiveAlphaBetaAgent(DefensiveAStarAgent):

    def __init__(self, index, time_for_computing=.1):
        super().__init__(index, time_for_computing)
        self.depth = 2  # 2 full rounds (piso 1 and 2) so it never exceeds the 0.1s move timer

    def choose_action(self, game_state):
        my_pos = nearest_point(game_state.get_agent_position(self.index))

        # Trigger Alpha-Beta for invaders within 5 tiles, or enemies within 3 tiles at the border
        nearby_enemies = []
        for i in self.get_opponents(game_state):
            enemy = game_state.get_agent_state(i)
            if enemy.get_position() is not None:
                dist = self.get_maze_distance(my_pos, nearest_point(enemy.get_position()))
                if (enemy.is_pacman and dist <= 5) or dist <= 3:
                    nearby_enemies.append(i)

        if not nearby_enemies:
            return super().choose_action(game_state)

        agents = [self.index] + nearby_enemies
        maximum = float('-inf')
        alpha = float('-inf')
        beta = float('inf')
        maxmove = None
        acciones = [a for a in game_state.get_legal_actions(self.index) if a != Directions.STOP]
        if not acciones:
            acciones = game_state.get_legal_actions(self.index)

        for a in acciones:
            juego = game_state.generate_successor(self.index, a)
            value = self.min_value(juego, 1, alpha, beta, 1, agents)

            if value > maximum:
                maximum = value
                maxmove = a

            if maximum > beta:
                return maxmove

            alpha = max(alpha, maximum)

        return maxmove

    def max_value(self, game_state, piso, alpha, beta, agents):
        if game_state.is_over() or piso > self.depth:
            return self.evaluation_function(game_state)

        finalvalue = float('-inf')
        acciones = game_state.get_legal_actions(self.index)
        if not acciones:
            return self.evaluation_function(game_state)

        for a in acciones:
            juego = game_state.generate_successor(self.index, a)
            value = self.min_value(juego, piso, alpha, beta, 1, agents)
            finalvalue = max(finalvalue, value)

            if finalvalue > beta:
                return finalvalue

            alpha = max(alpha, finalvalue)

        return finalvalue

    def min_value(self, game_state, piso, alpha, beta, fantasma, agents):
        if game_state.is_over() or piso > self.depth:
            return self.evaluation_function(game_state)

        curr_agent = agents[fantasma]
        if game_state.get_agent_state(curr_agent).get_position() is None:
            return self.evaluation_function(game_state)

        finalvalue = float('inf')
        acciones = game_state.get_legal_actions(curr_agent)
        if not acciones:
            return self.evaluation_function(game_state)

        for a in acciones:
            juego = game_state.generate_successor(curr_agent, a)

            if fantasma + 1 == len(agents):
                value = self.max_value(juego, piso + 1, alpha, beta, agents)
            else:
                value = self.min_value(juego, piso, alpha, beta, fantasma + 1, agents)

            finalvalue = min(finalvalue, value)

            if finalvalue < alpha:
                return finalvalue

            beta = min(beta, finalvalue)

        return finalvalue

    def evaluation_function(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        my_pos = nearest_point(my_state.get_position())

        enemies = [game_state.get_agent_state(i) for i in self.get_opponents(game_state)]
        invaders = [e for e in enemies if e.is_pacman and e.get_position() is not None]

        # Only forbid crossing into enemy territory when NOT pursuing an active invader
        if not invaders and (my_pos in self.enemy_territory or my_state.is_pacman):
            return -9999

        score = self.get_score(game_state) * 200
        score -= len(invaders) * 1000

        if invaders:
            min_invader_dist = min(
                self.get_maze_distance(my_pos, nearest_point(e.get_position()))
                for e in invaders
            )
            if my_state.scared_timer > 0:
                score -= abs(min_invader_dist - 2) * 25
            else:
                score -= min_invader_dist * 35
        else:
            border_enemies = [e for e in enemies if e.get_position() is not None]
            if border_enemies:
                min_border_dist = min(
                    self.get_maze_distance(my_pos, nearest_point(e.get_position()))
                    for e in border_enemies
                )
                score -= min_border_dist * 5

        return score
