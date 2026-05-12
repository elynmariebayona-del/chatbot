import tkinter as tk
import mysql.connector
import string

# ── DATABASE CONNECTION ──────────────────────────────────────
import mysql.connector

print("Testing MySQL...")

try:
    conn = mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",
        connection_timeout=5
    )

    print("CONNECTED!")

except Exception as e:
    print(e)
cursor = conn.cursor(dictionary=True)

# ── NLP HELPERS ──────────────────────────────────────────────
def preprocess(text):
    text = text.lower()
    text = text.translate(str.maketrans('', '', string.punctuation))
    return set(text.split())

def jaccard(set1, set2):
    if not set1 or not set2:
        return 0
    return len(set1 & set2) / len(set1 | set2)

# ── DATABASE QUERIES ─────────────────────────────────────────
def get_intent_response(user_tokens):
    cursor.execute("SELECT pattern, response FROM intents")
    rows = cursor.fetchall()
    best_score = 0
    best_response = None
    for row in rows:
        score = jaccard(user_tokens, preprocess(row['pattern']))
        if score > best_score:
            best_score = score
            best_response = row['response']
    if best_score >= 0.3:
        return best_response
    return None

def search_books(keyword):
    like = f"%{keyword}%"
    cursor.execute("""
        SELECT b.title, b.author,
               SUM(CASE WHEN bc.status='available' THEN 1 ELSE 0 END) AS available,
               SUM(CASE WHEN bc.status='on_loan' THEN 1 ELSE 0 END) AS borrowed
        FROM books b
        JOIN book_copies bc ON b.book_id = bc.book_id
        WHERE b.title LIKE %s OR b.author LIKE %s
        GROUP BY b.book_id
    """, (like, like))
    return cursor.fetchall()

def list_all_books():
    cursor.execute("""
        SELECT b.title, b.author,
               SUM(CASE WHEN bc.status='available' THEN 1 ELSE 0 END) AS available,
               SUM(CASE WHEN bc.status='on_loan' THEN 1 ELSE 0 END) AS borrowed
        FROM books b
        JOIN book_copies bc ON b.book_id = bc.book_id
        GROUP BY b.book_id
    """)
    return cursor.fetchall()

# ── CHATBOT LOGIC ────────────────────────────────────────────
def get_response(user_input):
    tokens = preprocess(user_input)

    # Search command
    if 'search' in tokens or ('find' in tokens and 'book' in tokens):
        keywords = tokens - {'search', 'find', 'book', 'me', 'show'}
        keyword = ' '.join(keywords) if keywords else ''
        results = search_books(keyword)
        if results:
            lines = [
                f"{r['title']} by {r['author']} — "
                f"Available: {r['available']} | Borrowed: {r['borrowed']}"
                for r in results
            ]
            return '\n'.join(lines)
        return "No books found matching that keyword."

    # List command
    if 'list' in tokens or ('show' in tokens and 'book' in tokens) or \
       ('all' in tokens and 'book' in tokens):
        results = list_all_books()
        lines = [
            f"{r['title']} by {r['author']} — "
            f"Available: {r['available']} | Borrowed: {r['borrowed']}"
            for r in results
        ]
        return '\n'.join(lines)

    # Intent match from database
    response = get_intent_response(tokens)
    if response:
        return response

    return "I'm not sure about that. Try: 'search book [title]' or 'list books'."

# ── TKINTER GUI ──────────────────────────────────────────────
def send_message(event=None):
    user_text = entry.get().strip()
    if not user_text:
        return
    chat_display.config(state=tk.NORMAL)
    chat_display.insert(tk.END, f"You: {user_text}\n", "user")
    response = get_response(user_text)
    chat_display.insert(tk.END, f"Bot: {response}\n\n", "bot")
    chat_display.config(state=tk.DISABLED)
    chat_display.see(tk.END)
    entry.delete(0, tk.END)

# Window setup
root = tk.Tk()
root.title("Library Chatbot")
root.geometry("750x520")
root.configure(bg="#f0f0f0")

# Chat display
frame = tk.Frame(root, bg="#f0f0f0")
frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

chat_display = tk.Text(
    frame,
    yscrollcommand=scrollbar.set,
    state=tk.DISABLED,
    wrap=tk.WORD,
    font=("Arial", 11),
    bg="#ffffff",
    padx=10,
    pady=10
)
chat_display.pack(fill=tk.BOTH, expand=True)
chat_display.tag_config("user", foreground="#0000aa")
chat_display.tag_config("bot", foreground="#007700")
scrollbar.config(command=chat_display.yview)

# Input area
bottom = tk.Frame(root, bg="#f0f0f0")
bottom.pack(fill=tk.X, padx=10, pady=5)

entry = tk.Entry(bottom, font=("Arial", 12))
entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
entry.bind("<Return>", send_message)

send_btn = tk.Button(
    bottom, text="Send",
    command=send_message,
    bg="#28a745", fg="white",
    font=("Arial", 11),
    padx=15
)
send_btn.pack(side=tk.RIGHT, padx=(5, 0))

root.mainloop()