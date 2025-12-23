"""
Quiz Oyunu İstemcisi
Bu istemci sunucuya bağlanır ve kullanıcının quiz oynamasını sağlar.
"""

import socket
import threading
import sys

# Sunucu ayarları
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5555

# İstemci durumu
client_socket = None
player_name = ""
running = True


def receive_messages():
    """Sunucudan gelen mesajları dinle ve işle"""
    global running
    
    while running:
        try:
            message = client_socket.recv(4096).decode("utf-8").strip()
            
            if not message:
                break
            
            # Mesaj tipine göre işle
            if message.startswith("WELCOME:"):
                # Hoş geldin mesajı - isim isteniyor
                welcome_text = message.replace("WELCOME:", "")
                print(f"\n{welcome_text}")
                name = input("İsminiz: ").strip()
                if name:
                    client_socket.sendall(f"NAME:{name}".encode("utf-8"))
                    global player_name
                    player_name = name
                else:
                    client_socket.sendall("NAME:Oyuncu".encode("utf-8"))
                    player_name = "Oyuncu"
            
            elif message.startswith("JOINED:"):
                # Oyuna katıldı mesajı
                print(f"\n{message.replace('JOINED:', '')}")
            
            elif message.startswith("SYSTEM:"):
                # Sistem mesajı (diğer oyuncuların katılımı vb.)
                print(f"\n[📢] {message.replace('SYSTEM:', '')}")
            
            elif message.startswith("GAME_START:"):
                # Oyun başladı
                print(f"\n{'='*50}")
                print(f"🎮 {message.replace('GAME_START:', '')}")
                print(f"{'='*50}\n")
            
            elif message.startswith("QUESTION:"):
                # Yeni soru geldi
                question_data = message.replace("QUESTION:", "")
                parts = question_data.split("|")
                
                question_text = parts[0]
                options = []
                points = 10
                
                for part in parts[1:]:
                    if part.startswith("POINTS:"):
                        points = int(part.replace("POINTS:", ""))
                    else:
                        options.append(part)
                
                # Soruyu göster
                print(f"\n{'='*50}")
                print(f"❓ SORU ({points} puan)")
                print(f"{'='*50}")
                print(f"{question_text}\n")
                
                for option in options:
                    if option.strip():
                        print(f"  {option}")
                
                print(f"{'='*50}")
                
                # Cevap al
                while True:
                    try:
                        answer = input("\n💭 Cevabınızı girin (0-3): ").strip()
                        if answer.isdigit() and 0 <= int(answer) <= 3:
                            client_socket.sendall(f"ANSWER:{answer}".encode("utf-8"))
                            break
                        else:
                            print("⚠️  Lütfen 0, 1, 2 veya 3 girin!")
                    except KeyboardInterrupt:
                        client_socket.sendall("QUIT".encode("utf-8"))
                        return
            
            elif message.startswith("CORRECT:"):
                # Doğru cevap
                print(f"\n✅ {message.replace('CORRECT:', '')}")
            
            elif message.startswith("WRONG:"):
                # Yanlış cevap
                print(f"\n❌ {message.replace('WRONG:', '')}")
            
            elif message.startswith("LEADERBOARD:"):
                # Skor tablosu
                leaderboard = message.replace("LEADERBOARD:", "")
                print(f"\n{leaderboard}")
            
            elif message.startswith("GAME_END:"):
                # Oyun bitti
                end_message = message.replace("GAME_END:", "")
                print(f"\n{'='*50}")
                print(end_message)
                print(f"{'='*50}\n")
            
            elif message.startswith("WINNER:"):
                # Kazanan
                print(f"\n🎉 {message.replace('WINNER:', '')}\n")
            
            elif message.startswith("RESTART:"):
                # Yeniden başlatma mesajı
                restart_msg = message.replace("RESTART:", "")
                print(f"\n🔄 {restart_msg}")
            
            elif message.startswith("NEW_GAME:"):
                # Yeni oyun başlıyor
                new_game_msg = message.replace("NEW_GAME:", "")
                print(f"\n{'='*50}")
                print(f"🎮 {new_game_msg}")
                print(f"{'='*50}\n")
            
            elif message.startswith("ERROR:"):
                # Hata mesajı
                print(f"\n⚠️  {message.replace('ERROR:', '')}")
            
            else:
                # Bilinmeyen mesaj tipi
                print(f"\n[Sunucu] {message}")
        
        except ConnectionResetError:
            print("\n[❌] Sunucu bağlantısı kesildi.")
            break
        except Exception as e:
            if running:
                print(f"\n[HATA] Mesaj alma hatası: {e}")
            break


def main():
    """Ana istemci fonksiyonu"""
    global client_socket, running
    
    print("=" * 50)
    print("🎯 ÇOK OYUNCULU QUIZ OYUNU")
    print("=" * 50)
    print(f"Sunucuya bağlanılıyor: {SERVER_HOST}:{SERVER_PORT}...\n")
    
    try:
        # Sunucuya bağlan
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((SERVER_HOST, SERVER_PORT))
        print("✅ Sunucuya bağlanıldı!\n")
        
        # Mesaj alma thread'ini başlat
        receive_thread = threading.Thread(target=receive_messages, daemon=True)
        receive_thread.start()
        
        # Ana döngü - kullanıcı çıkış yapana kadar bekle
        try:
            while running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\n[👋] Çıkılıyor...")
            running = False
            client_socket.sendall("QUIT".encode("utf-8"))
    
    except ConnectionRefusedError:
        print(f"❌ Sunucuya bağlanılamadı! Sunucunun {SERVER_HOST}:{SERVER_PORT} adresinde çalıştığından emin olun.")
    except Exception as e:
        print(f"❌ Hata: {e}")
    finally:
        running = False
        if client_socket:
            try:
                client_socket.close()
            except:
                pass
        print("İstemci kapatıldı.")


if __name__ == "__main__":
    import time
    main()
