"""
Çok Oyunculu Quiz Sunucusu
Bu sunucu birden fazla oyuncunun aynı anda bağlanıp quiz oynamasını sağlar.
Her oyuncu sorulara cevap verir ve gerçek zamanlı skor takibi yapılır.
"""
import socket
import threading
import json
import time

# Sunucu ayarları
HOST = "0.0.0.0"
PORT = 5555
MAX_PLAYERS = 10

# Oyun durumu
players = {}  # {socket: {"name": str, "score": int, "answered": bool}}
questions = []
current_question_index = -1
game_started = False
game_lock = threading.Lock()

def load_questions():
    """Soruları JSON dosyasından yükle"""
    global questions
    try:
        with open("questions.json", "r", encoding="utf-8") as f:
            questions = json.load(f)
        print(f"[SUNUCU] {len(questions)} soru yüklendi.")
        return True
    except Exception as e:
        print(f"[HATA] Sorular yüklenemedi: {e}")
        return False

def broadcast_message(message, exclude_socket=None):
    """Tüm oyunculara mesaj gönder"""
    formatted_msg = f"{message}\n"
    for player_socket in list(players.keys()):
        if player_socket != exclude_socket:
            try:
                player_socket.sendall(formatted_msg.encode("utf-8"))
            except:
                remove_player(player_socket)

def send_to_player(player_socket, message):
    """Belirli bir oyuncuya mesaj gönder"""
    try:
        player_socket.sendall(f"{message}\n".encode("utf-8"))
    except:
        remove_player(player_socket)

def remove_player(player_socket):
    """Oyuncuyu oyundan çıkar"""
    with game_lock:
        if player_socket in players:
            name = players[player_socket]["name"]
            del players[player_socket]
            print(f"[SUNUCU] {name} ayrıldı.")
            broadcast_message(f"SYSTEM:{name} oyundan ayrıldı.")
            check_and_trigger_next()

def start_game():
    """Oyunu başlat"""
    global game_started, current_question_index
    with game_lock:
        if game_started or len(players) == 0:
            return
        game_started = True
        current_question_index = -1
    
    broadcast_message("GAME_START:Yeni oyun başlıyor! Hazır olun...")
    time.sleep(3)
    send_next_question()

def send_next_question():
    """Bir sonraki soruyu gönder"""
    global current_question_index
    with game_lock:
        current_question_index += 1
        
        # Sorular bittiyse oyunu bitir ve başa sar
        if current_question_index >= len(questions):
            threading.Thread(target=end_game).start()
            return

        # Yeni soru için herkesin durumunu sıfırla
        for p in players.values():
            p["answered"] = False

        q = questions[current_question_index]
        message = f"QUESTION:{q['question']}|" + "|".join([f"{i}. {o}" for i, o in enumerate(q['options'])])
        broadcast_message(message)
        print(f"[SUNUCU] Soru {current_question_index + 1}/{len(questions)} gönderildi.")

def process_answer(player_socket, answer_str):
    """Oyuncunun cevabını işle"""
    with game_lock:
        if not game_started or player_socket not in players:
            return
        
        player = players[player_socket]
        if player["answered"]: return

        player["answered"] = True
        q = questions[current_question_index]
        
        try:
            ans = int(answer_str)
            if ans == q["correct"]:
                player["score"] += q["points"]
                send_to_player(player_socket, f"CORRECT:Doğru! Puanınız: {player['score']}")
            else:
                send_to_player(player_socket, f"WRONG:Yanlış! Doğru cevap: {q['options'][q['correct']]}")
        except:
            pass

    check_and_trigger_next()

def check_and_trigger_next():
    """Herkes cevap verdi mi kontrol et"""
    with game_lock:
        if not game_started or not players: return
        # Eğer herkes cevap verdiyse sonraki soruya geç
        if all(p["answered"] for p in players.values()):
            threading.Thread(target=wait_and_next).start()

def wait_and_next():
    time.sleep(2)
    send_next_question()

def end_game():
    """Oyunu bitir ve 5 saniye sonra yeniden başlat"""
    global game_started
    print("[SUNUCU] Oyun bitti, sonuçlar açıklanıyor...")
    
    sorted_players = sorted(players.values(), key=lambda x: x["score"], reverse=True)
    leaderboard = "\n".join([f"{p['name']}: {p['score']} Puan" for p in sorted_players])
    
    broadcast_message(f"GAME_END:=== OYUN BİTTİ ===\n{leaderboard}")
    
    if sorted_players:
        broadcast_message(f"WINNER:🏆 Kazanan: {sorted_players[0]['name']}!")

    time.sleep(5) 
    
    with game_lock:
        game_started = False
        for p in players.values():
            p["score"] = 0
            p["answered"] = False
    
    print("[SUNUCU] Yeni oyun tetikleniyor...")
    start_game()

def handle_client(client_socket, addr):
    global game_started, current_question_index
    try:
        send_to_player(client_socket, "WELCOME:İsminizi girin:")
        name = client_socket.recv(1024).decode("utf-8").strip().replace("NAME:", "")
        if not name: name = f"Oyuncu_{addr[1]}"

        with game_lock:
            players[client_socket] = {"name": name, "score": 0, "answered": False}
        
        broadcast_message(f"SYSTEM:{name} katıldı. Toplam: {len(players)}")
        
        # --- KRİTİK DÜZELTME: 2. Oyuncu bağlandığında mevcut soruyu alması için ---
        if game_started and current_question_index >= 0:
            q = questions[current_question_index]
            msg = f"QUESTION:{q['question']}|" + "|".join([f"{i}. {o}" for i, o in enumerate(q['options'])])
            send_to_player(client_socket, msg)
            send_to_player(client_socket, "SYSTEM:Oyun devam ediyor, şu anki soruya katılabilirsiniz!")
        
        # İlk oyuncu bağlandığında oyun başlamadıysa başlat
        if not game_started:
            threading.Thread(target=start_game).start()

        while True:
            data = client_socket.recv(1024).decode("utf-8").strip()
            if not data: break
            if data.startswith("ANSWER:"):
                process_answer(client_socket, data.replace("ANSWER:", ""))
    except:
        pass
    finally:
        remove_player(client_socket)

def main():
    if not load_questions(): return
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_PLAYERS)
    print(f"[SUNUCU] {HOST}:{PORT} dinleniyor...\n")
    
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    main()