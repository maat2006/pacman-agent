# my_team.py
# ---------------
# Licensing Information: Please do not distribute or publish solutions to this
# project. You are free to use and extend these projects for educational
# purposes. The Pacman AI projects were developed at UC Berkeley, primarily by
# John DeNero (denero@cs.berkeley.edu) and Dan Klein (klein@cs.berkeley.edu).
# For more info, see http://inst.eecs.berkeley.edu/~cs188/sp09/pacman.html

import random
import time
from collections import deque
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
    # our final team: minimax attacker + alpha-beta defender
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
        # save the spawn point, we use it later to detect when we got eaten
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

        # almost no food left -> just run back to the start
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

        # break ties randomly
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

        # column right at the middle of the map, on OUR side
        if self.red:
            border_x = (width // 2) - 1
        else:
            border_x = width // 2

        # every free tile on that column = places where we can go home and bank food
        self.home_border = []
        for y in range(height):
            if not game_state.has_wall(border_x, y):
                self.home_border.append((border_x, y))

        # all tiles that belong to our side
        if self.red:
            home_xs = range(0, border_x + 1)
        else:
            home_xs = range(border_x, width)
        self.home_territory = set()
        for x in home_xs:
            for y in range(height):
                self.home_territory.add((x, y))

        # last 6 positions, used to detect when we get stuck going back and forth
        self.recent_positions = deque(maxlen=6)

    def a_star_heuristic(self, state, problem):
        # distance to the closest goal (maze distance, so it never overestimates)
        if not problem.food:
            return 0
        best = 9999
        for goal in problem.food:
            d = self.get_maze_distance(state, goal)
            if d < best:
                best = d
        return best

    def get_safe_home_goals(self, my_pos, ghosts):
        """Prefer border crossings that are close to us AND far from active ghosts."""
        if not ghosts:
            return self.home_border
        scored = []
        for b in self.home_border:
            dist_me = self.get_maze_distance(my_pos, b)
            dist_ghost = 9999
            for g in ghosts:
                d = self.get_maze_distance(g, b)
                if d < dist_ghost:
                    dist_ghost = d
            # Strongly penalize border exits that a ghost is camping
            if dist_ghost <= 2:
                safety_penalty = 20
            elif dist_ghost <= 4:
                safety_penalty = 8
            else:
                safety_penalty = 0
            scored.append((dist_me + safety_penalty, b))
        scored.sort(key=lambda x: x[0])
        # only keep the 3 best exits
        best_exits = []
        for item in scored[:3]:
            best_exits.append(item[1])
        return best_exits

    def get_dynamic_carry_limit(self, closest_ghost, safely_scared):
        """Exploit open space when defenders are far/dead; bank early when pressured."""
        # ghosts are scared -> we can carry as much as we want
        if safely_scared:
            return float('inf')
        # the closer the ghost, the less food we risk carrying
        if closest_ghost > 9:
            return 8
        elif closest_ghost > 6:
            return 5
        elif closest_ghost > 4:
            return 3
        else:
            return 1

    def get_astar_action(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        my_pos = nearest_point(game_state.get_agent_position(self.index))
        food_list = self.get_food(game_state).as_list()
        capsules = self.get_capsules(game_state)

        # check if any enemy is scared (we ate a capsule)
        enemies = []
        for i in self.get_opponents(game_state):
            enemies.append(game_state.get_agent_state(i))
        scared_timers = []
        for e in enemies:
            if e.scared_timer > 0:
                scared_timers.append(e.scared_timer)
        any_scared = len(scared_timers) > 0
        min_scared = 0
        if any_scared:
            min_scared = min(scared_timers)

        ghosts = []
        ghost_danger_zone = set()
        close_scared_ghosts = []

        # look at every visible enemy ghost
        for e in enemies:
            pos = e.get_position()
            if not e.is_pacman and pos is not None:
                g_pos = nearest_point(pos)
                dist = self.get_maze_distance(my_pos, g_pos)
                if e.scared_timer <= 1:
                    # dangerous ghost: block its tile and the tiles next to it
                    ghosts.append(g_pos)
                    ghost_danger_zone.add(g_pos)
                    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                        nb = (g_pos[0] + dx, g_pos[1] + dy)
                        # (we don't block our own side, ghosts can't eat us there)
                        if nb not in self.home_territory and nb != my_pos:
                            ghost_danger_zone.add(nb)
                elif dist <= 3 and e.scared_timer > dist + 1:
                    # scared ghost that is close and stays scared long enough -> free kill
                    close_scared_ghosts.append(g_pos)

        # each agent moves once every 4 timeleft ticks
        moves_left = game_state.data.timeleft // 4
        min_home_dist = 9999
        for b in self.home_border:
            d = self.get_maze_distance(my_pos, b)
            if d < min_home_dist:
                min_home_dist = d

        # if time (or scared timer) is about to end and we carry food, go home now
        running_out_of_time = my_state.num_carrying > 0 and moves_left <= min_home_dist + 4
        scared_running_out = any_scared and my_state.num_carrying > 0 and min_scared <= min_home_dist + 4
        safely_scared = any_scared and not scared_running_out

        closest_ghost = float('inf')
        for g in ghosts:
            d = self.get_maze_distance(my_pos, g)
            if d < closest_ghost:
                closest_ghost = d
        carry_limit = self.get_dynamic_carry_limit(closest_ghost, safely_scared)

        # Grab a capsule if it's on our way (<= 3 tiles) and an active ghost is nearby
        nearby_capsules = []
        for c in capsules:
            if not safely_scared and closest_ghost <= 7 and self.get_maze_distance(my_pos, c) <= 3:
                nearby_capsules.append(c)

        safe_home = self.get_safe_home_goals(my_pos, ghosts)

        # choose the goal, order = priority
        if running_out_of_time or scared_running_out:
            goals = safe_home
        elif close_scared_ghosts:
            goals = close_scared_ghosts
        elif nearby_capsules:
            goals = nearby_capsules
        elif my_state.num_carrying >= carry_limit and len(food_list) > 2:
            # carrying enough, go bank it
            goals = safe_home
        elif len(food_list) <= 2:
            # almost won, go home
            goals = safe_home
        else:
            # Prefer food far from active ghosts when a ghost is visible
            if ghosts:
                safe_food = []
                for f in food_list:
                    closest = 9999
                    for g in ghosts:
                        d = self.get_maze_distance(g, f)
                        if d < closest:
                            closest = d
                    if closest > 3:
                        safe_food.append(f)
                if safe_food:
                    goals = safe_food
                else:
                    goals = food_list
            else:
                goals = food_list

        # Block tiles we just bounced between if we are stuck in a 2-tile loop
        extra_blocked = set()
        if len(self.recent_positions) >= 4 and len(set(self.recent_positions)) <= 2:
            for pos in self.recent_positions:
                if pos != my_pos:
                    extra_blocked.add(pos)

        problem = search.FoodSearchProblem(
            game_state, my_pos, goals, list(ghost_danger_zone | extra_blocked)
        )
        path = search.a_star_search(problem, self.a_star_heuristic)

        # no safe path found -> retry blocking only the ghosts themselves
        if not path:
            problem = search.FoodSearchProblem(game_state, my_pos, goals, ghosts)
            path = search.a_star_search(problem, self.a_star_heuristic)

        if path:
            return path[0]

        # nothing works, just stay still
        return Directions.STOP

    def choose_action(self, game_state):
        my_pos = nearest_point(game_state.get_agent_position(self.index))
        self.recent_positions.append(my_pos)
        return self.get_astar_action(game_state)


class DefensiveAStarAgent(ReflexCaptureAgent):

    def register_initial_state(self, game_state):
        super().register_initial_state(game_state)
        width = game_state.data.layout.width
        height = game_state.data.layout.height
        self.mid_y = height // 2
        if self.red:
            border_x = (width // 2) - 1
        else:
            border_x = width // 2

        # Block enemy territory during normal patrolling
        if self.red:
            enemy_xs = range(border_x + 1, width)
        else:
            enemy_xs = range(0, border_x)
        self.enemy_territory = set()
        for x in enemy_xs:
            for y in range(height):
                self.enemy_territory.add((x, y))

        # Find open border crossings
        # (a crossing is only real if both sides of it are free, no wall)
        if self.red:
            other_x = border_x + 1
        else:
            other_x = border_x - 1
        entrances = []
        for y in range(height):
            if not game_state.has_wall(border_x, y) and not game_state.has_wall(other_x, y):
                entrances.append((border_x, y))
        # fallback for weird maps with no real crossing
        if not entrances:
            for y in range(height):
                if not game_state.has_wall(border_x, y):
                    entrances.append((border_x, y))

        # Pick ~4 evenly spaced patrol points along the border
        step = max(1, len(entrances) // 4)
        self.patrol_points = []
        for i in range(0, len(entrances), step):
            self.patrol_points.append(entrances[i])
        self.patrol_idx = 0
        self.patrol_target = None

    def a_star_heuristic(self, state, problem):
        # same heuristic as the offensive one
        if not problem.food:
            return 0
        best = 9999
        for goal in problem.food:
            d = self.get_maze_distance(state, goal)
            if d < best:
                best = d
        return best

    def choose_action(self, game_state):
        my_pos = nearest_point(game_state.get_agent_position(self.index))
        opponents = self.get_opponents(game_state)
        enemies = []
        for i in opponents:
            enemies.append(game_state.get_agent_state(i))

        # 1. If an enemy Pacman is visible, allow crossing border walls to pursue
        visible = []
        for e in enemies:
            if e.is_pacman and e.get_position() is not None:
                visible.append(nearest_point(e.get_position()))
        if visible:
            # chase mode, forget the patrol for now
            self.patrol_target = None
            goals = visible
            blocked = set()
        else:
            # 2. Stay strictly in own territory while patrolling
            # reached the point (or no point yet) -> move to the next one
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
        self.start_time = 0
        self.in_danger_mode = False

    def choose_action(self, game_state):
        # we need this to stop minimax before the time limit
        self.start_time = time.time()
        my_state = game_state.get_agent_state(self.index)
        my_pos = nearest_point(my_state.get_position())
        self.recent_positions.append(my_pos)

        # on our own side there is no danger, plain A* is enough
        if not my_state.is_pacman:
            self.in_danger_mode = False
            return self.get_astar_action(game_state)

        # Hysteresis: enter Minimax at dist <= 4, stay in Minimax until dist >= 6
        if self.in_danger_mode:
            trigger_dist = 5
        else:
            trigger_dist = 4
        nearby_ghosts = []
        for i in self.get_opponents(game_state):
            enemy = game_state.get_agent_state(i)
            if not enemy.is_pacman and enemy.get_position() is not None and enemy.scared_timer <= 1:
                if self.get_maze_distance(my_pos, nearest_point(enemy.get_position())) <= trigger_dist:
                    nearby_ghosts.append(i)

        # no ghost close enough -> back to A*
        if not nearby_ghosts:
            self.in_danger_mode = False
            return self.get_astar_action(game_state)

        self.in_danger_mode = True
        agents = [self.index] + nearby_ghosts
        # with 2 ghosts the tree gets too big, so only look 1 step ahead
        if len(agents) > 2:
            search_depth = 1
        else:
            search_depth = self.depth
        max_score = float('-inf')
        move = None
        # avoid STOP unless it's the only option
        acciones = []
        for a in game_state.get_legal_actions(self.index):
            if a != Directions.STOP:
                acciones.append(a)
        if not acciones:
            acciones = game_state.get_legal_actions(self.index)

        for a in acciones:
            # out of time, use the best move we have so far
            if time.time() - self.start_time > 0.075 and move is not None:
                break
            juego = game_state.generate_successor(self.index, a)
            score = self.minimax(juego, piso=0, agent=1, agents=agents, max_depth=search_depth)

            if score > max_score:
                max_score = score
                move = a

        if move is not None:
            return move
        return self.get_astar_action(game_state)

    def minimax(self, game_state, piso, agent, agents, max_depth):
        # stop if game is over, max depth reached or we ran out of time
        if game_state.is_over() or piso == max_depth or (time.time() - self.start_time > 0.075):
            return self.evaluation_function(game_state)

        curr_agent = agents[agent]
        # we can't see this agent anymore, so we can't simulate it
        if game_state.get_agent_state(curr_agent).get_position() is None:
            return self.evaluation_function(game_state)

        acciones = game_state.get_legal_actions(curr_agent)
        if not acciones:
            return self.evaluation_function(game_state)

        num_agents = len(agents)

        if curr_agent == self.index:
            # our turn -> max
            final_value = float('-inf')
            for i in acciones:
                juego = game_state.generate_successor(curr_agent, i)
                if agent + 1 == num_agents:
                    value = self.minimax(juego, piso + 1, 0, agents, max_depth)
                else:
                    value = self.minimax(juego, piso, agent + 1, agents, max_depth)
                final_value = max(final_value, value)
        else:
            # ghost turn -> min (we assume they play the worst move for us)
            final_value = float('inf')
            for a in acciones:
                juego = game_state.generate_successor(curr_agent, a)
                if agent + 1 == num_agents:
                    value = self.minimax(juego, piso + 1, 0, agents, max_depth)
                else:
                    value = self.minimax(juego, piso, agent + 1, agents, max_depth)
                final_value = min(final_value, value)

        return final_value

    def evaluation_function(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        new_pos = nearest_point(my_state.get_position())
        new_food = self.get_food(game_state).as_list()

        # getting sent back to spawn = we died, worst case
        if new_pos == self.start:
            return -9999

        # base score: game score + bonus for the food we are carrying
        score = self.get_score(game_state) * 200 + my_state.num_carrying * 50

        # Anti-oscillation penalty for stepping onto recently visited tiles
        if new_pos in self.recent_positions:
            score -= 12 * self.recent_positions.count(new_pos)

        moves_left = game_state.data.timeleft // 4
        min_home = 9999
        for b in self.home_border:
            d = self.get_maze_distance(new_pos, b)
            if d < min_home:
                min_home = d
        running_out_of_time = my_state.num_carrying > 0 and moves_left <= min_home + 4

        min_active_ghost_dist = float('inf')
        for i in self.get_opponents(game_state):
            enemy = game_state.get_agent_state(i)
            ghost_pos = enemy.get_position()
            if ghost_pos is not None and not enemy.is_pacman:
                ghost_dist = self.get_maze_distance(new_pos, nearest_point(ghost_pos))
                if enemy.scared_timer <= 1:
                    min_active_ghost_dist = min(min_active_ghost_dist, ghost_dist)
                    if ghost_dist <= 1:
                        # ghost is right next to us, we get eaten
                        return -9999
                    elif ghost_dist == 2:
                        score -= 55
                    else:
                        score -= 12.0 / ghost_dist
                elif ghost_dist <= 3 and enemy.scared_timer > ghost_dist + 1:
                    # scared ghost nearby, nice to be close to eat it
                    score += 30.0 / (ghost_dist + 1)

        # In danger mode, prioritize banking any carried food or grabbing a close capsule
        if running_out_of_time or my_state.num_carrying >= 1 or len(new_food) <= 2:
            # closer to home = better
            score += max(1, my_state.num_carrying) * 35.0 / (min_home + 1)
        elif new_food:
            min_food = 9999
            for f in new_food:
                d = self.get_maze_distance(new_pos, f)
                if d < min_food:
                    min_food = d
            score += 10.0 / (min_food + 1)

        # dead end with a ghost close = trapped, so penalize it
        if my_state.is_pacman and min_active_ghost_dist <= 4:
            exits = 0
            for a in game_state.get_legal_actions(self.index):
                if a != Directions.STOP:
                    exits += 1
            if exits <= 1:
                score -= 90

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

        # nobody close -> normal A* patrol / chase
        if not nearby_enemies:
            return super().choose_action(game_state)

        agents = [self.index] + nearby_enemies
        maximum = float('-inf')
        alpha = float('-inf')
        beta = float('inf')
        maxmove = None
        # same as the attacker, avoid STOP if we can
        acciones = []
        for a in game_state.get_legal_actions(self.index):
            if a != Directions.STOP:
                acciones.append(a)
        if not acciones:
            acciones = game_state.get_legal_actions(self.index)

        # root node (max), we try each of our moves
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
        # piso = how many full rounds we already played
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

            # prune
            if finalvalue > beta:
                return finalvalue

            alpha = max(alpha, finalvalue)

        return finalvalue

    def min_value(self, game_state, piso, alpha, beta, fantasma, agents):
        # fantasma = index inside `agents` of the enemy that moves now
        if game_state.is_over() or piso > self.depth:
            return self.evaluation_function(game_state)

        curr_agent = agents[fantasma]
        # lost sight of this enemy, can't keep simulating
        if game_state.get_agent_state(curr_agent).get_position() is None:
            return self.evaluation_function(game_state)

        finalvalue = float('inf')
        acciones = game_state.get_legal_actions(curr_agent)
        if not acciones:
            return self.evaluation_function(game_state)

        for a in acciones:
            juego = game_state.generate_successor(curr_agent, a)

            if fantasma + 1 == len(agents):
                # last enemy moved, back to us and next round
                value = self.max_value(juego, piso + 1, alpha, beta, agents)
            else:
                value = self.min_value(juego, piso, alpha, beta, fantasma + 1, agents)

            finalvalue = min(finalvalue, value)

            # prune
            if finalvalue < alpha:
                return finalvalue

            beta = min(beta, finalvalue)

        return finalvalue

    def evaluation_function(self, game_state):
        my_state = game_state.get_agent_state(self.index)
        my_pos = nearest_point(my_state.get_position())

        enemies = []
        for i in self.get_opponents(game_state):
            enemies.append(game_state.get_agent_state(i))
        invaders = []
        for e in enemies:
            if e.is_pacman and e.get_position() is not None:
                invaders.append(e)

        # Only forbid crossing into enemy territory when NOT pursuing an active invader
        if not invaders and (my_pos in self.enemy_territory or my_state.is_pacman):
            return -9999

        score = self.get_score(game_state) * 200
        # every invader we can see is bad for us
        score -= len(invaders) * 1000

        if invaders:
            min_invader_dist = 9999
            for e in invaders:
                d = self.get_maze_distance(my_pos, nearest_point(e.get_position()))
                if d < min_invader_dist:
                    min_invader_dist = d
            if my_state.scared_timer > 0:
                # we are scared, so don't get too close (stay around 2 tiles away)
                score -= abs(min_invader_dist - 2) * 25
            else:
                # closer to the invader is better
                score -= min_invader_dist * 35
        else:
            # no invaders: stay close to any enemy we can see near the border
            border_enemies = []
            for e in enemies:
                if e.get_position() is not None:
                    border_enemies.append(e)
            if border_enemies:
                min_border_dist = 9999
                for e in border_enemies:
                    d = self.get_maze_distance(my_pos, nearest_point(e.get_position()))
                    if d < min_border_dist:
                        min_border_dist = d
                score -= min_border_dist * 5

        return score
