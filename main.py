import arcade
import random
import os
import copy
from typing import Set, Tuple, List, Dict, Optional
from collections import deque

SCREEN_WIDTH = 840
SCREEN_HEIGHT = 840
SCREEN_TITLE = "Labyrinth — Player vs AI"

ROWS = 7
COLS = 7
TILE_SIZE = 96
BOARD_WIDTH = COLS * TILE_SIZE
BOARD_HEIGHT = ROWS * TILE_SIZE
BOARD_LEFT = (SCREEN_WIDTH - BOARD_WIDTH) // 2
BOARD_BOTTOM = (SCREEN_HEIGHT - BOARD_HEIGHT) // 2

ASSET_DIR = "assets"

TREASURE_FILES = {
    "diamond": "diamond.png", "crown": "crown.png", "map": "map.png",
    "key": "key.png", "coin": "coin.png", "jewel": "jewel.png",
    "skull": "skull.png", "ring": "ring.png", "sword": "sword.png",
    "chest": "chest.png", "book": "book.png", "helmet": "helmet.png"
}
ALL_TREASURES = list(TREASURE_FILES.keys())

EMOJI_MAP = {
    "diamond": "💎", "crown": "👑", "map": "🗺",
    "key": "🗝", "coin": "🪙", "jewel": "💍",
    "skull": "💀", "ring": "💍", "sword": "🗡",
    "chest": "📦", "book": "📘", "helmet": "🪖"
}

def load_texture_safe(filename):
    path = os.path.join(ASSET_DIR, filename)
    if os.path.exists(path):
        try:
            return arcade.load_texture(path)
        except Exception:
            return None
    return None

textures = {name: load_texture_safe(fname) for name, fname in TREASURE_FILES.items()}

class Tile:
    """Represents the logical state of a single tile."""
    SHAPE_CONNECTIONS = {
        'I': (True, False, True, False),
        'L': (True, True, False, False),
        'T': (True, True, False, True),
        'Cross': (True, True, True, True)
    }

    def __init__(self, canonical_shape: str, rotation_deg: int, treasure: Optional[str] = None, is_fixed: bool = False):
        if canonical_shape not in self.SHAPE_CONNECTIONS:
            raise ValueError(f"Invalid canonical shape: {canonical_shape}")
        
        self.shape = canonical_shape
        self.rotation = rotation_deg
        self.treasure = treasure
        self.is_fixed = is_fixed

    def get_connections(self) -> Set[str]:
        base_connections = self.SHAPE_CONNECTIONS[self.shape]
        num_rotations = (self.rotation // 90) % 4
        rotated = list(base_connections)
        
        for _ in range(num_rotations):
            rotated = [rotated[3], rotated[0], rotated[1], rotated[2]]
            
        connections = set()
        if rotated[0]: connections.add('N')
        if rotated[1]: connections.add('E')
        if rotated[2]: connections.add('S')
        if rotated[3]: connections.add('W')
        return connections

    def rotate(self, amount_deg: int):
        if not self.is_fixed:
            self.rotation = (self.rotation + amount_deg) % 360

    def copy(self):
        return Tile(self.shape, self.rotation, self.treasure, self.is_fixed)


class Player:
    """Represents a player with a sequence of goals."""
    def __init__(self, name: str, color: tuple, home_pos: Tuple[int, int], is_human: bool = False):
        self.name = name
        self.color = color
        self.home_pos = home_pos
        self.current_pos = home_pos
        self.is_human = is_human
        
        self.goal_sequence: List[str] = []
        self.current_goal_index: int = 0
        self.has_all_treasures: bool = False

    def set_goal_sequence(self, goals: List[str]):
        self.goal_sequence = goals
        self.current_goal_index = 0
        
    def get_current_goal_name(self) -> str:
        if self.has_all_treasures:
            return "HOME"
        if self.current_goal_index < len(self.goal_sequence):
            return self.goal_sequence[self.current_goal_index]
        return "None"

    def check_goal_achieved(self, tile: Tile) -> bool:
        """Returns True if a treasure was collected (tile matched current goal)."""
        if self.has_all_treasures:
            return False
        
        current_goal_name = self.get_current_goal_name()
        if tile and tile.treasure == current_goal_name:
            # collect it
            tile.treasure = None
            self.current_goal_index += 1
            if self.current_goal_index == len(self.goal_sequence):
                self.has_all_treasures = True
            return True
        return False
                
    def check_win(self):
        if self.has_all_treasures and self.current_pos == self.home_pos:
            return True
        return False

def draw_tile_marble(left, right, bottom, top):
    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, arcade.color.BEIGE)
    inset = 6
    arcade.draw_lrbt_rectangle_filled(left + inset, right - inset, bottom + inset, top - inset, (235, 230, 220, 255))
    arcade.draw_lrbt_rectangle_outline(left + 1, right - 1, bottom + 1, top - 1, arcade.color.DIM_GRAY, 2)
    hl_w = (right - left) * 0.6
    arcade.draw_triangle_filled(left + 2, top - 2, left + 2 + hl_w, top - 2, left + 2, top - 2 - hl_w, (255, 255, 255, 18))
    arcade.draw_triangle_filled(right - 2, bottom + 2, right - 2 - hl_w, bottom + 2, right - 2, bottom + 2 + hl_w, (0, 0, 0, 18))

def draw_treasure_with_texture(kind, x, y, size=34):
    tex = textures.get(kind)
    if tex:
        try:
            arcade.draw_texture_rectangle(x, y, size, size, tex)
            return True
        except Exception:
            pass
    return False

def draw_tile_paths(tile: Tile, x: int, y: int, path_width=20):
    hw = TILE_SIZE // 2
    w = path_width
    connections = tile.get_connections()
    # center
    arcade.draw_lrbt_rectangle_filled(x - w/2, x + w/2, y - w/2, y + w/2, arcade.color.GRAY)
    if 'N' in connections:
        arcade.draw_lrbt_rectangle_filled(x - w/2, x + w/2, y, y + hw, arcade.color.GRAY)
    if 'S' in connections:
        arcade.draw_lrbt_rectangle_filled(x - w/2, x + w/2, y - hw, y, arcade.color.GRAY)
    if 'E' in connections:
        arcade.draw_lrbt_rectangle_filled(x, x + hw, y - w/2, y + w/2, arcade.color.GRAY)
    if 'W' in connections:
        arcade.draw_lrbt_rectangle_filled(x - hw, x, y - w/2, y + w/2, arcade.color.GRAY)
    arcade.draw_circle_outline(x, y, w * 0.8, (200, 200, 200, 160), 2)

def draw_player_token(px: int, py: int, color: tuple, peg_radius=18):
    arcade.draw_circle_filled(px + 5, py - 6, peg_radius, (0, 0, 0, 60))
    arcade.draw_circle_filled(px, py, peg_radius, color)
    arcade.draw_ellipse_filled(px - 6, py + 8, peg_radius * 0.8, peg_radius * 0.5, (255, 255, 255, 70))
    arcade.draw_circle_outline(px, py, peg_radius, arcade.color.BLACK, 2)

class Labyrinth(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        arcade.set_background_color((25, 25, 30))

        self.board: List[List[Optional[Tile]]] = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.spare_tile: Optional[Tile] = None
        self.players: List[Player] = []
        self.current_player_index: int = 0
        self.game_state: str = 'SLIDE' 
        self.tile_to_insert: Optional[Tile] = None
        self.empty_spot: Optional[Tuple[int, int]] = None
        self.reachable_tiles: Set[Tuple[int, int]] = set()
        self.last_slide_action: Optional[Tuple[str, int, str]] = None 
        self.arrow_hotspots: List[Dict] = []
        self.winner: Optional[Player] = None
        self.pass_count = 0 
        self.turn_end_delay = 0.5
        self.waiting_for_turn_end = False
        self.turn_delay_timer = 0.0

        self.ai_is_thinking = False
        self.ai_think_timer = 0.0
        self.AI_THINK_DELAY = 0.8

        self.sound_move = None
        self.sound_treasure = None
        self.sound_three = None
        self.sound_win = None
        self.sound_lose = None

        self.setup_game()

    def setup_game(self):
        """Initializes the board, 2 players, and spare tile."""
        
        try:
            self.sound_move = arcade.load_sound("sounds/move.mp3")
        except Exception:
            self.sound_move = None
        try:
            self.sound_treasure = arcade.load_sound("sounds/treasure.mp3")
        except Exception:
            self.sound_treasure = None
        try:
            self.sound_three = arcade.load_sound("sounds/3treasure.mp3")
        except Exception:
            self.sound_three = None
        try:
            self.sound_win = arcade.load_sound("sounds/win.mp3")
        except Exception:
            self.sound_win = None
        try:
            self.sound_lose = arcade.load_sound("sounds/lose.mp3")
        except Exception:
            self.sound_lose = None
        

                # Background music
        # --- Background Music ---
        try:
            self.bgm = arcade.Sound("sounds/bgm.mp3", streaming=True)
            self.bgm_player = self.bgm.play(volume=0.3, loop=True)
        except Exception as e:
            print("Background music error:", e)



        self.players = [
            Player('Player 1', arcade.color.PURPLE_HEART, (ROWS-1, 0), True),
            Player('Player 2 (AI)', arcade.color.CRIMSON, (0, COLS-1), False)
        ]
        self.pass_count = 0

        movable_shapes = []
        movable_shapes.extend(['I'] * 12); movable_shapes.extend(['L'] * 10)
        movable_shapes.extend(['T'] * 6); movable_shapes.extend(['Cross'] * 6)
        random.shuffle(movable_shapes)

        treasures_to_place = list(ALL_TREASURES)
        random.shuffle(treasures_to_place)

        fixed_tile_treasures = []
        
        self.board[0][0] = Tile('L', 180, None, is_fixed=True)
        self.board[0][COLS-1] = Tile('L', 270, None, is_fixed=True)
        self.board[ROWS-1][0] = Tile('L', 90, None, is_fixed=True)
        self.board[ROWS-1][COLS-1] = Tile('L', 0, None, is_fixed=True)
        
        for r in range(0, ROWS, 2):
            for c in range(0, COLS, 2):
                if self.board[r][c] is None:
                    treasure = treasures_to_place.pop()
                    fixed_tile_treasures.append(treasure)
                    rot = random.choice([0, 90, 180, 270])
                    self.board[r][c] = Tile('T', rot, treasure, is_fixed=True)

        movable_treasures = list(ALL_TREASURES)
        random.shuffle(movable_treasures) 
        
        for r in range(ROWS):
            for c in range(COLS):
                if self.board[r][c] is None: 
                    shape = movable_shapes.pop()
                    rot = random.choice([0, 90, 180, 270])
                    treasure = movable_treasures.pop() if movable_treasures else None
                    self.board[r][c] = Tile(shape, rot, treasure, is_fixed=False)

        shape = movable_shapes.pop()
        rot = random.choice([0, 90, 180, 270])
        treasure = movable_treasures.pop() if movable_treasures else None
        self.spare_tile = Tile(shape, rot, treasure, is_fixed=False)
        self.tile_to_insert = None

        goal_pool = fixed_tile_treasures[:6]
        random.shuffle(goal_pool)
        
        self.players[0].set_goal_sequence(goal_pool[:3])
        self.players[1].set_goal_sequence(goal_pool[3:])
                
        self.current_player_index = 0
        self.game_state = 'SLIDE'
        self.create_arrow_hotspots()
        
        print(f"--- Game Setup Complete ---")
        for p in self.players:
            print(f"{p.name} at {p.home_pos}. Goals: {p.goal_sequence}")
        print(f"It is {self.players[self.current_player_index].name}'s turn (State: {self.game_state})")

    def create_arrow_hotspots(self):
        self.arrow_hotspots = []
        arrow_size = TILE_SIZE // 2 - 10
        for r in [1, 3, 5]:
            y = BOARD_BOTTOM + r * TILE_SIZE + TILE_SIZE // 2
            x_left = BOARD_LEFT - arrow_size // 2
            self.arrow_hotspots.append({
                'rect': (x_left - arrow_size//2, y - arrow_size//2, arrow_size, arrow_size),
                'action': ('row', r, 'left'),
                'draw_points': [(x_left + 10, y), (x_left - 10, y - 10), (x_left - 10, y + 10)]
            })
            x_right = BOARD_LEFT + BOARD_WIDTH + arrow_size // 2
            self.arrow_hotspots.append({
                'rect': (x_right - arrow_size//2, y - arrow_size//2, arrow_size, arrow_size),
                'action': ('row', r, 'right'),
                'draw_points': [(x_right - 10, y), (x_right + 10, y - 10), (x_right + 10, y + 10)]
            })
        for c in [1, 3, 5]:
            x = BOARD_LEFT + c * TILE_SIZE + TILE_SIZE // 2
            y_down = BOARD_BOTTOM - arrow_size // 2
            self.arrow_hotspots.append({
                'rect': (x - arrow_size//2, y_down - arrow_size//2, arrow_size, arrow_size),
                'action': ('col', c, 'down'),
                'draw_points': [(x, y_down - 10), (x - 10, y_down + 10), (x + 10, y_down + 10)]
            })
            y_up = BOARD_BOTTOM + BOARD_HEIGHT + arrow_size // 2
            self.arrow_hotspots.append({
                'rect': (x - arrow_size//2, y_up - arrow_size//2, arrow_size, arrow_size),
                'action': ('col', c, 'up'),
                'draw_points': [(x, y_up + 10), (x - 10, y_up - 10), (x + 10, y_up - 10)]
            })

    def get_tile_coords(self, r: int, c: int) -> Tuple[int, int, int, int, int, int]:
        half = TILE_SIZE // 2
        x = BOARD_LEFT + c * TILE_SIZE + half
        y = BOARD_BOTTOM + r * TILE_SIZE + half
        left = x - half; right = x + half
        bottom = y - half; top = y + half
        return x, y, left, right, bottom, top

    def get_tile_at_pixel(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        
        if x < BOARD_LEFT or x >= BOARD_LEFT + BOARD_WIDTH or \
           y < BOARD_BOTTOM or y >= BOARD_BOTTOM + BOARD_HEIGHT:
            return None
        c = int((x - BOARD_LEFT) // TILE_SIZE)
        r = int((y - BOARD_BOTTOM) // TILE_SIZE)
        return r, c

    def on_draw(self):
        self.clear()
       
        frame_out_left = BOARD_LEFT - 18; frame_out_right = BOARD_LEFT + BOARD_WIDTH + 18
        frame_out_bottom = BOARD_BOTTOM - 18; frame_out_top = BOARD_BOTTOM + BOARD_HEIGHT + 18
        arcade.draw_lrbt_rectangle_filled(frame_out_left - 6, frame_out_right + 6, frame_out_bottom - 6, frame_out_top + 6, (0, 0, 0, 180))
        arcade.draw_lrbt_rectangle_filled(frame_out_left, frame_out_right, frame_out_bottom, frame_out_top, (30, 60, 110))
        arcade.draw_lrbt_rectangle_filled(frame_out_left + 8, frame_out_right - 8, frame_out_bottom + 8, frame_out_top - 8, (190, 160, 120))
        arcade.draw_lrbt_rectangle_filled(frame_out_left + 8, frame_out_right - 8, frame_out_top - 26, frame_out_top - 8, (220, 200, 150))
        arcade.draw_lrbt_rectangle_filled(BOARD_LEFT, BOARD_LEFT + BOARD_WIDTH, BOARD_BOTTOM, BOARD_BOTTOM + BOARD_HEIGHT, (245, 240, 235))

        for r in range(ROWS):
            for c in range(COLS):
                tile = self.board[r][c]
                x, y, left, right, bottom, top = self.get_tile_coords(r, c)
                
                if (r, c) == self.empty_spot:
                    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, arcade.color.YELLOW)
                    arcade.draw_text("?", x - 10, y - 15, arcade.color.BLACK, 30, bold=True)
                    continue
                if not tile: continue 

                draw_tile_marble(left, right, bottom, top)
                draw_tile_paths(tile, x, y)
                # draw treasure emoji or texture if present
                if tile.treasure:
                    # try texture first
                    drew = draw_treasure_with_texture(tile.treasure, x, y)
                    if not drew:
                        emoji = EMOJI_MAP.get(tile.treasure, "?")
                        # draw emojis in white text so system color emoji appears normally
                        arcade.draw_text(emoji, x - 12, y - 18, arcade.color.WHITE, 28)
                if tile.is_fixed:
                     rivet_r = 3
                     arcade.draw_circle_filled(left + 8, top - 8, rivet_r, (80, 60, 40)); arcade.draw_circle_filled(right - 8, top - 8, rivet_r, (80, 60, 40))
                     arcade.draw_circle_filled(left + 8, bottom + 8, rivet_r, (80, 60, 40)); arcade.draw_circle_filled(right - 8, bottom + 8, rivet_r, (80, 60, 40))
                if (r, c) in self.reachable_tiles:
                    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (0, 255, 0, 70))

        # --- Draw Players ---
        for idx, player in enumerate(self.players):
            r, c = player.current_pos
            px, py, _, _, _, _ = self.get_tile_coords(r, c)
            # offset so tokens don't overlap exactly
            if idx == 0: px -= 15; py += 15
            else: px += 15; py -= 15
            draw_player_token(px, py, player.color)
            
        # --- Draw UI spare tile ---
        arcade.draw_text("Spare Tile:", 20, SCREEN_HEIGHT - 100, arcade.color.WHITE, 16)
        spare_x, spare_y = 68, SCREEN_HEIGHT - 170
        spare_l, spare_r = spare_x - TILE_SIZE//2, spare_x + TILE_SIZE//2
        spare_b, spare_t = spare_y - TILE_SIZE//2, spare_y + TILE_SIZE//2
        draw_tile_marble(spare_l, spare_r, spare_b, spare_t)
        if self.spare_tile:
            draw_tile_paths(self.spare_tile, spare_x, spare_y)
            if self.spare_tile.treasure:
                drew = draw_treasure_with_texture(self.spare_tile.treasure, spare_x, spare_y)
                if not drew:
                    arcade.draw_text(EMOJI_MAP.get(self.spare_tile.treasure, "?"), spare_x - 12, spare_y - 18, arcade.color.WHITE, 28)
        
        # display the tile to insert while in INSERT state
        if self.game_state == 'INSERT' and self.tile_to_insert:
            arcade.draw_text("Your Tile (R to rotate):", 20, SCREEN_HEIGHT - 260, arcade.color.YELLOW, 16)
            ins_x, ins_y = 68, SCREEN_HEIGHT - 330
            ins_l, ins_r = ins_x - TILE_SIZE//2, ins_x + TILE_SIZE//2
            ins_b, ins_t = ins_y - TILE_SIZE//2, ins_y + TILE_SIZE//2
            draw_tile_marble(ins_l, ins_r, ins_b, ins_t)
            draw_tile_paths(self.tile_to_insert, ins_x, ins_y)
            if self.tile_to_insert.treasure:
                drew = draw_treasure_with_texture(self.tile_to_insert.treasure, ins_x, ins_y)
                if not drew:
                    arcade.draw_text(EMOJI_MAP.get(self.tile_to_insert.treasure, "?"), ins_x - 12, ins_y - 18, arcade.color.WHITE, 28)
            arcade.draw_lrbt_rectangle_outline(ins_l, ins_r, ins_b, ins_t, arcade.color.YELLOW, 4)
        
        # Turn & goal UI
        current_player = self.players[self.current_player_index]
        arcade.draw_text(f"Turn: {current_player.name}", 20, 60, current_player.color, 20, bold=True)
        goal_name = current_player.get_current_goal_name()
        goal_text = f"Goal: {goal_name}"
        if current_player.has_all_treasures:
             arcade.draw_text("(Got all treasures!)", 20, 5, arcade.color.GOLD, 14)
        arcade.draw_text(goal_text, 20, 30, arcade.color.WHITE, 16)

        # show remaining goals as emoji for both players in sidebar
        left_x = SCREEN_WIDTH - 220
        y0 = SCREEN_HEIGHT - 60
        for i, p in enumerate(self.players):
            label = f"{p.name}: "
            arcade.draw_text(label, left_x, y0 - i*60, p.color, 14)
            # show remaining goals
            goals = p.goal_sequence[p.current_goal_index:]
            s = ""
            for g in goals:
                s += EMOJI_MAP.get(g, "?") + " "
            arcade.draw_text(s, left_x + 70, y0 - i*60, arcade.color.WHITE, 18)

        if self.ai_is_thinking:
            arcade.draw_text("AI is thinking...", SCREEN_WIDTH // 2, SCREEN_HEIGHT - 60, arcade.color.YELLOW, 18, anchor_x="center")

        if self.waiting_for_turn_end:
            arcade.draw_text("Turn ending...", SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80, arcade.color.YELLOW, 14, anchor_x="center")

        arcade.draw_text(f"Action: {self.game_state}", SCREEN_WIDTH - 200, 60, arcade.color.WHITE, 18)
        arcade.draw_text("P: Pass Turn", SCREEN_WIDTH - 200, 30, arcade.color.GRAY, 16)
        self.draw_arrows()
        
        # --- Winner / Draw ---
        if self.game_state == 'GAME_OVER' and self.winner:
            arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 180))
            arcade.draw_text(f"{self.winner.name} Wins!", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, self.winner.color, 60, anchor_x="center", anchor_y="center")
        elif self.game_state == 'GAME_OVER':
             arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 180))
             arcade.draw_text("DRAW GAME", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, arcade.color.WHITE, 60, anchor_x="center", anchor_y="center")


    def draw_arrows(self):
        for arrow in self.arrow_hotspots:
            if self.get_undo_action(self.last_slide_action) == arrow['action']:
                color = arcade.color.RED
            elif self.game_state == 'SLIDE':
                color = arcade.color.WHITE
            else:
                color = arcade.color.GRAY
            arcade.draw_polygon_filled(arrow['draw_points'], color)


    # --- Game Logic / Interaction ---
    
    def on_key_press(self, key, modifiers):
        # block input if game over or while we're waiting for the turn to finish / AI thinking
        if self.game_state == 'GAME_OVER' or self.waiting_for_turn_end or self.ai_is_thinking:
            return

        current_player = self.players[self.current_player_index]
        # only human can use keys (player 1)
        if not current_player.is_human:
            return

        # rotate spare tile when inserting
        if self.game_state == 'INSERT' and key == arcade.key.R:
            if self.tile_to_insert:
                self.tile_to_insert.rotate(90)
                print("Rotated tile to insert.")
            return

        # allow pass during SLIDE
        if self.game_state == 'SLIDE' and key == arcade.key.P:
            print(f"{current_player.name} passes their turn.")
            self.last_slide_action = ('pass', -1, 'none')
            self.pass_count += 1
            self.next_turn()
            return

    def on_mouse_press(self, x, y, button, modifiers):
        if self.game_state == 'GAME_OVER' or self.waiting_for_turn_end or self.ai_is_thinking:
            return
        current_player = self.players[self.current_player_index]
        if not current_player.is_human:
            return

        if self.game_state == 'SLIDE':
            self.handle_slide_click(x, y)
        elif self.game_state == 'INSERT':
            self.handle_insert_click(x, y)
        elif self.game_state == 'MOVE':
            self.handle_move_click(x, y)

    def handle_slide_click(self, x, y):
        for arrow in self.arrow_hotspots:
            rx, ry, w, h = arrow['rect']
            if rx < x < rx + w and ry < y < ry + h:
                action = arrow['action']
                
                if action == self.get_undo_action(self.last_slide_action):
                    print("Cannot undo the last slide action.")
                    return
                print(f"Slide action: {action}")
                self.pass_count = 0
                self.perform_slide(action)
                return

    def get_undo_action(self, action: Optional[Tuple[str, int, str]]) -> Optional[Tuple[str, int, str]]:
        if not action: return None
        slide_type, index, direction = action
        if slide_type == 'row':
            return ('row', index, 'left' if direction == 'right' else 'right')
        if slide_type == 'col':
            return ('col', index, 'up' if direction == 'down' else 'down')
        return None

    def perform_slide(self, action: Tuple[str, int, str]):
        slide_type, index, direction = action
        dislodged_tile = None
        
        # NOTE: We interpret 'left' as "insert from left" (push to right),
        # 'right' as "insert from right" (push to left).
        # 'up' as "insert from top" (push down), 'down' as "insert from bottom" (push up).
        if slide_type == 'row':
            r = index
            if direction == 'left':
                # insert from left: tiles shift to the right; rightmost pops out
                dislodged_tile = self.board[r][COLS-1]
                for c in range(COLS - 1, 0, -1):
                    self.board[r][c] = self.board[r][c-1]
                self.board[r][0] = None
                self.empty_spot = (r, 0)
            elif direction == 'right':
                # insert from right: tiles shift to the left; leftmost pops out
                dislodged_tile = self.board[r][0]
                for c in range(0, COLS - 1):
                    self.board[r][c] = self.board[r][c+1]
                self.board[r][COLS-1] = None
                self.empty_spot = (r, COLS-1)
        elif slide_type == 'col':
            c = index
            if direction == 'down':
                # insert from bottom: tiles shift up; top pops out
                dislodged_tile = self.board[ROWS-1][c]
                for r in range(ROWS - 1, 0, -1):
                    self.board[r][c] = self.board[r-1][c]
                self.board[0][c] = None
                self.empty_spot = (0, c)
            elif direction == 'up':
                # insert from top: tiles shift down; bottom pops out
                dislodged_tile = self.board[0][c]
                for r in range(0, ROWS - 1):
                    self.board[r][c] = self.board[r+1][c]
                self.board[ROWS-1][c] = None
                self.empty_spot = (ROWS-1, c)

        if dislodged_tile is not None:
            # play slide sound
            if self.sound_move:
                arcade.play_sound(self.sound_move)
            # swapped semantics matching two-step in your original code:
            self.tile_to_insert = self.spare_tile
            self.spare_tile = dislodged_tile
            self.game_state = 'INSERT'
            self.last_slide_action = action
            # update player positions so players follow board movement
            self.update_player_positions(action)
        else:
            print("Error: Slide action failed.")
            
    def update_player_positions(self, action: Tuple[str, int, str]):
        slide_type, index, direction = action
        for player in self.players:
            r, c = player.current_pos
            if slide_type == 'row' and r == index:
                if direction == 'left':
                    # inserting from left pushes players right by +1
                    player.current_pos = (r, (c + 1) % COLS)
                elif direction == 'right':
                    # inserting from right pushes players left by -1
                    player.current_pos = (r, (c - 1) % COLS)
            elif slide_type == 'col' and c == index:
                if direction == 'down':
                    # insert from bottom -> push up (r+1)
                    player.current_pos = ((r + 1) % ROWS, c)
                elif direction == 'up':
                    # insert from top -> push down (r-1)
                    player.current_pos = ((r - 1) % ROWS, c)

    def handle_insert_click(self, x, y):
        clicked_tile = self.get_tile_at_pixel(x, y)
        
        if self.empty_spot is None:
            print("No empty spot to insert into.")
            return

        if clicked_tile == self.empty_spot:
            print(f"Inserting tile at {self.empty_spot}")
            r, c = self.empty_spot
            # place tile_to_insert into board
            self.board[r][c] = self.tile_to_insert
            # if any player was on the popped tile that became spare, we already moved them in update_player_positions
            self.check_player_insert(r, c)
            
            self.tile_to_insert = None
            self.empty_spot = None
            self.game_state = 'MOVE'
            
            player = self.players[self.current_player_index]
            self.reachable_tiles = self.get_reachable_tiles(player.current_pos, self.board)
            if not self.reachable_tiles:
                 print("No valid moves! Ending turn.")
                 self.next_turn()
        else:
            print(f"You must insert the tile into the empty spot at {self.empty_spot}")
            
    def check_player_insert(self, r: int, c: int):
        for player in self.players:
            if player.current_pos == (r, c):
                print(f"{player.name} was on the tile inserted into. Position remains {(r,c)}.")

    def get_reachable_tiles(self, start_pos: Tuple[int, int], board_state: List[List[Optional[Tile]]]) -> Set[Tuple[int, int]]:
        q = deque([start_pos])
        visited = {start_pos}
        
        if start_pos[0] < 0 or start_pos[0] >= ROWS or start_pos[1] < 0 or start_pos[1] >= COLS:
             return set()
        if not board_state[start_pos[0]][start_pos[1]]:
            return set()
        
        while q:
            r, c = q.popleft()
            current_tile = board_state[r][c]
            if not current_tile: continue
            
            connections = current_tile.get_connections()
            
            # N means r+1 (up), S means r-1 (down) — consistent with your coord system
            if 'N' in connections and r + 1 < ROWS:
                nr, nc = r + 1, c
                if (nr, nc) not in visited:
                    neighbor = board_state[nr][nc]
                    if neighbor and 'S' in neighbor.get_connections():
                        visited.add((nr, nc)); q.append((nr, nc))
            if 'S' in connections and r - 1 >= 0:
                nr, nc = r - 1, c
                if (nr, nc) not in visited:
                    neighbor = board_state[nr][nc]
                    if neighbor and 'N' in neighbor.get_connections():
                        visited.add((nr, nc)); q.append((nr, nc))
            if 'E' in connections and c + 1 < COLS:
                nr, nc = r, c + 1
                if (nr, nc) not in visited:
                    neighbor = board_state[nr][nc]
                    if neighbor and 'W' in neighbor.get_connections():
                        visited.add((nr, nc)); q.append((nr, nc))
            if 'W' in connections and c - 1 >= 0:
                nr, nc = r, c - 1
                if (nr, nc) not in visited:
                    neighbor = board_state[nr][nc]
                    if neighbor and 'E' in neighbor.get_connections():
                        visited.add((nr, nc)); q.append((nr, nc))
                        
        visited.discard(start_pos)
        return visited

    def handle_move_click(self, x, y):
        clicked_tile_pos = self.get_tile_at_pixel(x, y)
        
        if not clicked_tile_pos:
            print("Clicked outside the board.")
            return

        if clicked_tile_pos in self.reachable_tiles:
            player = self.players[self.current_player_index]
            r, c = clicked_tile_pos
            
            print(f"{player.name} moves to {(r, c)}")
            player.current_pos = (r, c)
            # play move sound
            if self.sound_move:
                arcade.play_sound(self.sound_move)
            
            # check treasure (detect if collected)
            tile = self.board[r][c]
            collected = False
            if tile:
                collected = player.check_goal_achieved(tile)
                if collected:
                    # play treasure sound
                    if self.sound_treasure:
                        arcade.play_sound(self.sound_treasure)
                    # if player now has all treasures (3), play 3treasure sound
                    if player.has_all_treasures and self.sound_three:
                        arcade.play_sound(self.sound_three)
            
            if player.check_win():
                self.handle_win(player)
            else:
                # small delay so player sees the move before turn switches
                self.waiting_for_turn_end = True
                self.turn_delay_timer = self.turn_end_delay
        else:
            print(f"Invalid move. {clicked_tile_pos} is not reachable.")
            
    # --- ### THIS IS THE FIXED FUNCTION ### ---
    def handle_win(self, player: Player):
        """Ends the game and declares a winner."""
        print(f"!!! GAME OVER: {player.name} WINS! ---")
        self.game_state = 'GAME_OVER'
        self.winner = player
        self.reachable_tiles.clear()
        self.waiting_for_turn_end = False
        self.ai_is_thinking = False
        # play win/lose sound
        if player.name.startswith("Player 1"):
            if self.sound_win:
                arcade.play_sound(self.sound_win)
        else:
            if self.sound_lose:
                arcade.play_sound(self.sound_lose)
        
    def next_turn(self):
        """Advances to the next player and resets the state."""
        
        if self.pass_count >= len(self.players):
            print("All players passed. Game is a draw.")
            self.game_state = 'GAME_OVER'
            self.winner = None
            return

        self.current_player_index = (self.current_player_index + 1) % len(self.players)
        self.game_state = 'SLIDE'
        self.reachable_tiles.clear()
        
        current_player = self.players[self.current_player_index]
        print(f"--- It is now {current_player.name}'s turn. ---")
        self.waiting_for_turn_end = False
        self.turn_delay_timer = 0.0

        # If next player is AI, start thinking timer
        if not current_player.is_human and self.game_state != 'GAME_OVER':
            self.ai_is_thinking = True
            self.ai_think_timer = self.AI_THINK_DELAY

    def on_update(self, delta_time: float):
        # drive the small delay after a move before switching turns
        if self.waiting_for_turn_end:
            self.turn_delay_timer -= delta_time
            if self.turn_delay_timer <= 0:
                # finalize turn change
                self.waiting_for_turn_end = False
                # move to next player (unless game ended)
                if self.game_state != 'GAME_OVER':
                    self.next_turn()

        # AI thinking timer
        if self.ai_is_thinking:
            self.ai_think_timer -= delta_time
            if self.ai_think_timer <= 0:
                self.ai_is_thinking = False
                # execute AI turn now
                self.run_ai_turn()

    # --- Minimax-lite + BFS AI functions ---
    def create_sim_state(self, slide_action: Tuple[str, int, str], rotation: int) -> Tuple[List[List[Optional[Tile]]], Tuple[int, int], Tuple[int,int]]:
        """FAST simulation. Build a simulated board for a candidate slide and a rotation of the spare."""
        sim_board = [[None for _ in range(COLS)] for _ in range(ROWS)]
        for r in range(ROWS):
            for c in range(COLS):
                if self.board[r][c]:
                    sim_board[r][c] = self.board[r][c].copy()
                else:
                    sim_board[r][c] = None
        sim_tile_to_insert = self.spare_tile.copy()
        sim_tile_to_insert.rotation = rotation
        
        slide_type, index, direction = slide_action
        empty_spot = (0, 0)
        
        if slide_type == 'row':
            r = index
            if direction == 'left':
                # insert from left: shift right, rightmost popped
                popped = sim_board[r][COLS-1]
                for c in range(COLS - 1, 0, -1):
                    sim_board[r][c] = sim_board[r][c-1]
                sim_board[r][0] = sim_tile_to_insert
                empty_spot = (r, COLS-1)
            elif direction == 'right':
                popped = sim_board[r][0]
                for c in range(0, COLS - 1):
                    sim_board[r][c] = sim_board[r][c+1]
                sim_board[r][COLS-1] = sim_tile_to_insert
                empty_spot = (r, 0)
        elif slide_type == 'col':
            c = index
            if direction == 'down':
                popped = sim_board[ROWS-1][c]
                for r in range(ROWS - 1, 0, -1):
                    sim_board[r][c] = sim_board[r-1][c]
                sim_board[0][c] = sim_tile_to_insert
                empty_spot = (ROWS-1, c)
            elif direction == 'up':
                popped = sim_board[0][c]
                for r in range(0, ROWS - 1):
                    sim_board[r][c] = sim_board[r+1][c]
                sim_board[ROWS-1][c] = sim_tile_to_insert
                empty_spot = (0, c)

        # compute simulated AI & human positions after slide
        ai_player = self.players[1]
        sim_ai_pos = self.get_updated_player_pos(ai_player.current_pos, slide_action)
        human_player = self.players[0]
        sim_human_pos = self.get_updated_player_pos(human_player.current_pos, slide_action)
        return sim_board, sim_ai_pos, sim_human_pos

    def find_shortest_path_bfs(self, start_pos: Tuple[int, int], goal_pos: Tuple[int, int], board_state: List[List[Optional[Tile]]]) -> int:
        """Return shortest path length (in steps) or a big number if unreachable."""
        if start_pos == goal_pos:
            return 0
        q = deque([(start_pos, 0)])
        visited = {start_pos}
        while q:
            (r, c), dist = q.popleft()
            if r < 0 or r >= ROWS or c < 0 or c >= COLS: continue
            tile = board_state[r][c]
            if not tile: continue
            con = tile.get_connections()
            # neighbors with required opposite connection
            if 'N' in con and r + 1 < ROWS:
                nr, nc = r + 1, c
                if (nr, nc) == goal_pos:
                    nb = board_state[nr][nc]
                    if nb and 'S' in nb.get_connections(): return dist + 1
                if (nr, nc) not in visited:
                    nb = board_state[nr][nc]
                    if nb and 'S' in nb.get_connections():
                        visited.add((nr, nc)); q.append(((nr, nc), dist + 1))
            if 'S' in con and r - 1 >= 0:
                nr, nc = r - 1, c
                if (nr, nc) == goal_pos:
                    nb = board_state[nr][nc]
                    if nb and 'N' in nb.get_connections(): return dist + 1
                if (nr, nc) not in visited:
                    nb = board_state[nr][nc]
                    if nb and 'N' in nb.get_connections():
                        visited.add((nr, nc)); q.append(((nr, nc), dist + 1))
            if 'E' in con and c + 1 < COLS:
                nr, nc = r, c + 1
                if (nr, nc) == goal_pos:
                    nb = board_state[nr][nc]
                    if nb and 'W' in nb.get_connections(): return dist + 1
                if (nr, nc) not in visited:
                    nb = board_state[nr][nc]
                    if nb and 'W' in nb.get_connections():
                        visited.add((nr, nc)); q.append(((nr, nc), dist + 1))
            if 'W' in con and c - 1 >= 0:
                nr, nc = r, c - 1
                if (nr, nc) == goal_pos:
                    nb = board_state[nr][nc]
                    if nb and 'E' in nb.get_connections(): return dist + 1
                if (nr, nc) not in visited:
                    nb = board_state[nr][nc]
                    if nb and 'E' in nb.get_connections():
                        visited.add((nr, nc)); q.append(((nr, nc), dist + 1))
        return 9999

    def run_ai_turn(self):
        """AI chooses insertion (minimax-lite) then inserts and moves toward its goal."""
        ai = self.players[1]
        human = self.players[0]
        print(f"{ai.name} thinking...")

        # Build candidate slides (exclude undo)
        candidates = []
        for r in [1, 3, 5]:
            candidates.append(('row', r, 'left'))
            candidates.append(('row', r, 'right'))
        for c in [1, 3, 5]:
            candidates.append(('col', c, 'up'))
            candidates.append(('col', c, 'down'))

        if self.last_slide_action is not None:
            # filter out exact undo of last action
            rev = self.get_undo_action(self.last_slide_action)
        else:
            rev = None

        best_score = None
        best_choice = None  # (slide_action, rotation, best_move_for_ai)
        # For each candidate slide and rotation evaluate
        for candidate in candidates:
            if candidate == rev:
                continue
            for rot in (0, 90, 180, 270):
                sim_board, sim_ai_pos, sim_human_pos = self.create_sim_state(candidate, rot)
                # find ai's goal pos in sim_board
                ai_goal_name = ai.get_current_goal_name()
                if ai_goal_name == "HOME":
                    ai_goal = ai.home_pos
                elif ai_goal_name == "None":
                    ai_goal = ai.home_pos
                else:
                    ai_goal = None
                    for rr in range(ROWS):
                        for cc in range(COLS):
                            if sim_board[rr][cc] and sim_board[rr][cc].treasure == ai_goal_name:
                                ai_goal = (rr, cc)
                                break
                        if ai_goal:
                            break
                    if ai_goal is None:
                        ai_goal = ai.home_pos

                # BFS from simulated AI position to goal
                ai_dist = self.find_shortest_path_bfs(sim_ai_pos, ai_goal, sim_board)
                # BFS from simulated human to human's goal (we want to hinder human by maximizing human_dist)
                human_goal_name = human.get_current_goal_name()
                if human_goal_name == "HOME":
                    human_goal = human.home_pos
                elif human_goal_name == "None":
                    human_goal = human.home_pos
                else:
                    human_goal = None
                    for rr in range(ROWS):
                        for cc in range(COLS):
                            if sim_board[rr][cc] and sim_board[rr][cc].treasure == human_goal_name:
                                human_goal = (rr, cc)
                                break
                        if human_goal:
                            break
                    if human_goal is None:
                        human_goal = human.home_pos

                human_dist = self.find_shortest_path_bfs(sim_human_pos, human_goal, sim_board)

                # score: prefer smaller ai_dist and larger human_dist
                # We'll minimize (ai_dist - human_dist). Lower is better.
                score = ai_dist - (human_dist * 0.5)  # human_dist weighted to be slightly important

                # tie-breaker: prefer smaller ai_dist
                if best_score is None or score < best_score:
                    # we also want the concrete best move for this sim_board (which reachable tile AI would choose)
                    sim_reachable = self.get_reachable_tiles(sim_ai_pos, sim_board)
                    sim_reachable.add(sim_ai_pos)
                    # pick move with minimum BFS distance to ai_goal
                    best_move = sim_ai_pos
                    best_move_dist = ai_dist
                    for mv in sim_reachable:
                        d = self.find_shortest_path_bfs(mv, ai_goal, sim_board)
                        if d < best_move_dist:
                            best_move_dist = d
                            best_move = mv
                    best_score = score
                    best_choice = (candidate, rot, best_move)

        # If no candidate (shouldn't happen), pass
        if best_choice is None:
            print("AI passes (no choice).")
            self.last_slide_action = ('pass', -1, 'none')
            self.pass_count += 1
            self.next_turn()
            return

        # Execute best_choice on real board
        slide_action, chosen_rot, chosen_move = best_choice
        print(f"AI selected slide {slide_action} with rotation {chosen_rot} -> move {chosen_move}")

        # perform slide (this sets tile_to_insert and empty_spot)
        self.perform_slide(slide_action)

        # rotate spare (tile_to_insert) then insert into empty_spot
        if self.tile_to_insert:
            self.tile_to_insert.rotation = chosen_rot
        if self.empty_spot:
            r, c = self.empty_spot
            # insert tile into board
            self.board[r][c] = self.tile_to_insert
            # swap spare already done in perform_slide
            self.tile_to_insert = None
            self.empty_spot = None

        # play move sound for AI pawn move (slide sound already played earlier)
        # Now compute reachable on real board for AI and move to chosen_move if reachable
        ai_pos_before = self.players[1].current_pos
        reachable = self.get_reachable_tiles(self.players[1].current_pos, self.board)
        reachable.add(self.players[1].current_pos)

        if chosen_move in reachable:
            self.players[1].current_pos = chosen_move
            if self.sound_move:
                arcade.play_sound(self.sound_move)
            print(f"AI moved from {ai_pos_before} to {chosen_move}")
            # check treasure
            tile = self.board[chosen_move[0]][chosen_move[1]]
            if tile:
                collected = self.players[1].check_goal_achieved(tile)
                if collected:
                    if self.sound_treasure:
                        arcade.play_sound(self.sound_treasure)
                    if self.players[1].has_all_treasures and self.sound_three:
                        arcade.play_sound(self.sound_three)
        else:
            # fallback: choose nearest reachable by BFS to AI goal
            ai_goal_loc = self.find_player_goal_location(self.players[1], self.board)
            best_mv = self.players[1].current_pos
            best_d = self.find_shortest_path_bfs(best_mv, ai_goal_loc, self.board)
            for mv in reachable:
                d = self.find_shortest_path_bfs(mv, ai_goal_loc, self.board)
                if d < best_d:
                    best_d = d; best_mv = mv
            self.players[1].current_pos = best_mv
            if self.sound_move:
                arcade.play_sound(self.sound_move)
            print(f"AI fallback moved to {best_mv}")
            tile = self.board[best_mv[0]][best_mv[1]]
            if tile:
                collected = self.players[1].check_goal_achieved(tile)
                if collected:
                    if self.sound_treasure:
                        arcade.play_sound(self.sound_treasure)
                    if self.players[1].has_all_treasures and self.sound_three:
                        arcade.play_sound(self.sound_three)

        if self.players[1].check_win():
            self.handle_win(self.players[1])
            return

        # finish AI turn (small delay so user sees move)
        self.waiting_for_turn_end = True
        self.turn_delay_timer = self.turn_end_delay

    # Helper used by AI sim creation
    def get_updated_player_pos(self, player_pos: Tuple[int, int], action: Tuple[str, int, str]) -> Tuple[int, int]:
        slide_type, index, direction = action
        r, c = player_pos
        
        if slide_type == 'row' and r == index:
            if direction == 'left': return (r, (c + 1) % COLS)
            elif direction == 'right': return (r, (c - 1) % COLS)
        elif slide_type == 'col' and c == index:
            if direction == 'down': return ((r + 1) % ROWS, c)
            elif direction == 'up': return ((r - 1) % ROWS, c)
        
        return player_pos

    def find_player_goal_location(self, player: Player, board_state: List[List[Optional[Tile]]]) -> Optional[Tuple[int, int]]:
        target_name = player.get_current_goal_name()
        
        if target_name == "HOME":
            return player.home_pos
        if target_name == "None":
            return None
            
        for r in range(ROWS):
            for c in range(COLS):
                if board_state[r][c] and board_state[r][c].treasure == target_name:
                    return (r, c)
        
        return player.home_pos

    # Minimal placeholder; old AI run isn't used directly elsewhere
    def run_ai_turn_old(self, dt=0):
        pass


def main():
    window = Labyrinth()
    arcade.run()
main()