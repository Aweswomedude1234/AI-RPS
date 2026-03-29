import cv2
import time
import random
import winsound
import threading

# --- ROBUST IMPORTS (WINDOWS) ---
try:
    import mediapipe as mp
    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
except (ImportError, AttributeError):
    from mediapipe.python.solutions import hands as mp_hands
    from mediapipe.python.solutions import drawing_utils as mp_draw

# --- GAME STATE VARIABLES ---
player_score = 0
ai_score = 0
tie_score = 0  # NEW: Tie counter
rps_classes = ["Rock", "Paper", "Scissors"]

state = "COUNTDOWN"
round_start_time = time.time()
countdown_time = 3
result_display_time = 3

ai_move = ""
final_player_move = ""
round_result = ""
elapsed = 0
is_paused = False
live_prediction = "Waiting for hand..."

# Pause Button Coordinates
button_rect = [20, 75, 120, 45] 

# --- AUDIO EFFECTS LOGIC ---
def play_sound(result):
    """Plays non-blocking sound effects based on the result."""
    if result == "WIN":
        # Happy double-beep
        winsound.Beep(800, 150)
        winsound.Beep(1200, 250)
    elif result == "LOSE":
        # Sad low boop
        winsound.Beep(300, 500)
    elif result == "TIE":
        # Neutral flat beep
        winsound.Beep(600, 300)

# --- INBUILT PAUSE BUTTON LOGIC ---
def mouse_click(event, x, y, flags, param):
    global is_paused
    if event == cv2.EVENT_LBUTTONDOWN:
        bx, by, bw, bh = button_rect
        if bx <= x <= bx + bw and by <= y <= by + bh:
            is_paused = not is_paused

# --- THE HARDCODED LOGIC ENGINE ---
def get_hand_gesture(hand_landmarks):
    lm = hand_landmarks.landmark
    index_up = lm[8].y < lm[6].y
    middle_up = lm[12].y < lm[10].y
    ring_up = lm[16].y < lm[14].y
    pinky_up = lm[20].y < lm[18].y
    
    if index_up and middle_up and not ring_up and not pinky_up:
        return "Scissors"
    elif index_up and middle_up and ring_up and pinky_up:
        return "Paper"
    elif not index_up and not middle_up and not ring_up and not pinky_up:
        return "Rock"
    else:
        return "Transitioning..."

# --- SYSTEM INITIALIZATION ---
hands = mp_hands.Hands(
    static_image_mode=False, 
    max_num_hands=1, 
    min_detection_confidence=0.7 
)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

cv2.namedWindow("RPS High-Accuracy AI", cv2.WINDOW_NORMAL)
cv2.resizeWindow("RPS High-Accuracy AI", 1280, 720)
cv2.setMouseCallback("RPS High-Accuracy AI", mouse_click)

print("System Ready. Click the Pause button on-screen, or press 'p' to pause, 'q' to quit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    results = hands.process(rgb_frame)
    live_prediction = "No Hand Detected"

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            live_prediction = get_hand_gesture(hand_landmarks)

            # Draw the Blue Bounding Box
            x_coords = [lm.x for lm in hand_landmarks.landmark]
            y_coords = [lm.y for lm in hand_landmarks.landmark]
            padding = 30
            x_min = max(0, int(min(x_coords) * w) - padding)
            y_min = max(0, int(min(y_coords) * h) - padding)
            x_max = min(w, int(max(x_coords) * w) + padding)
            y_max = min(h, int(max(y_coords) * h) + padding)
            cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (255, 0, 0), 2)

    # --- GAME LOOP LOGIC ---
    current_time = time.time()
    
    if is_paused:
        round_start_time = current_time - elapsed
        cv2.putText(frame, "PAUSED", (w//2 - 120, h//2), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 255, 255), 4)
    else:
        elapsed = current_time - round_start_time

        if state == "COUNTDOWN":
            time_left = countdown_time - int(elapsed)
            cv2.putText(frame, f"System Sees: {live_prediction}", (w//2 - 180, h//2 - 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 165, 0), 3)

            if time_left > 0:
                cv2.putText(frame, str(time_left), (w//2 - 20, h//2), cv2.FONT_HERSHEY_SIMPLEX, 4, (0, 0, 255), 5)
            else:
                state = "RESULT"
                final_player_move = live_prediction if live_prediction in rps_classes else "Invalid Move"
                ai_move = random.choice(rps_classes)

                if final_player_move in ["Invalid Move", "No Hand Detected"]:
                    round_result = "ROUND CANCELED"
                elif final_player_move == ai_move:
                    round_result = "TIE!"
                    tie_score += 1
                    threading.Thread(target=play_sound, args=("TIE",), daemon=True).start()
                elif (final_player_move == "Rock" and ai_move == "Scissors") or \
                     (final_player_move == "Paper" and ai_move == "Rock") or \
                     (final_player_move == "Scissors" and ai_move == "Paper"):
                    round_result = "YOU WIN!"
                    player_score += 1
                    threading.Thread(target=play_sound, args=("WIN",), daemon=True).start()
                else:
                    round_result = "AI WINS!"
                    ai_score += 1
                    threading.Thread(target=play_sound, args=("LOSE",), daemon=True).start()

        elif state == "RESULT":
            cv2.putText(frame, f"You: {final_player_move}", (50, h//2 - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            cv2.putText(frame, f"AI: {ai_move}", (w - 350, h//2 - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            
            color = (0, 255, 0) if "YOU WIN" in round_result else (0, 0, 255) if "AI" in round_result else (255, 255, 0)
            cv2.putText(frame, round_result, (w//2 - 150, h//2 + 50), cv2.FONT_HERSHEY_SIMPLEX, 2, color, 4)
            
            if elapsed > (countdown_time + result_display_time):
                state = "COUNTDOWN"
                round_start_time = time.time()

    # --- UI SCOREBOARD ---
    cv2.rectangle(frame, (0, 0), (w, 60), (0, 0, 0), -1)
    cv2.putText(frame, f"Player: {player_score}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    # Added Tie Score right in the middle
    cv2.putText(frame, f"Ties: {tie_score}", (w//2 - 60, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
    cv2.putText(frame, f"AI: {ai_score}", (w - 180, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    # --- UI INBUILT PAUSE BUTTON ---
    bx, by, bw, bh = button_rect
    btn_color = (0, 0, 200) if not is_paused else (0, 200, 0)
    btn_text = "PAUSE" if not is_paused else "RESUME"
    
    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), btn_color, -1)
    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (255, 255, 255), 2)
    cv2.putText(frame, btn_text, (bx + 15, by + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.imshow("RPS High-Accuracy AI", frame)
    
    # Keyboard backup
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'): 
        break
    elif key == ord('p'):
        is_paused = not is_paused

cap.release()
cv2.destroyAllWindows()