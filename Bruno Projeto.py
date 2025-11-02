from pymongo import MongoClient
from cryptography.fernet import Fernet, InvalidToken
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, filedialog
import os

# --- Chave persistente ---
try:
    with open("chave.key", "rb") as f:
        key = f.read()
except FileNotFoundError:
    key = Fernet.generate_key()
    with open("chave.key", "wb") as f:
        f.write(key)

cipher = Fernet(key)

# --- Conexão MongoDB ---
try:
    client = MongoClient("mongodb+srv://GCandy:GuiPiRy123@cluster0.ajjbyeu.mongodb.net/?appName=Cluster0")
    db = client.halloween
    col = db.cofre
except Exception as e:
    messagebox.showerror("Erro", f"Falha ao conectar ao MongoDB:\n{e}")
    raise SystemExit

# --- Funções ---
def add_doce():
    nome = in_nome.get().strip()
    doce = in_doce.get().strip()
    qtd_txt = in_qtd.get().strip()

    if not nome or not doce or not qtd_txt:
        messagebox.showwarning("Aviso", "Preencha todos os campos!")
        return

    try:
        qtd = int(qtd_txt)
    except ValueError:
        messagebox.showwarning("Aviso", "Quantidade deve ser um número inteiro!")
        return

    try:
        enc = cipher.encrypt(doce.encode()).decode()
        col.insert_one({
            "nome": nome,
            "doce": enc,
            "qtd": qtd,
            "data": datetime.utcnow().isoformat() + "Z"
        })
        messagebox.showinfo("✅ Sucesso", "Item registrado com sucesso!")
        in_nome.delete(0, tk.END)
        in_doce.delete(0, tk.END)
        in_qtd.delete(0, tk.END)
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao salvar no banco:\n{e}")

def ver_enc():
    box.delete("1.0", tk.END)
    docs = list(col.find())

    if not docs:
        box.insert(tk.END, "⚠️ Nenhum dado encontrado no banco.\n")
        return

    box.insert(tk.END, "🔐 Dados Criptografados:\n\n")
    for d in docs:
        box.insert(tk.END, f"👤 {d.get('nome', '?')} — 🍫 {d.get('doce', '?')} — 🔢 Qtd: {d.get('qtd', '?')}\n")

def ver_dec():
    box.delete("1.0", tk.END)
    docs = list(col.find())

    if not docs:
        box.insert(tk.END, "⚠️ Nenhum dado encontrado no banco.\n")
        return

    box.insert(tk.END, "🔓 Dados Descriptografados:\n\n")
    falhas = 0
    for d in docs:
        try:
            doce = cipher.decrypt(d["doce"].encode()).decode()
            box.insert(tk.END, f"👤 {d['nome']} possui {d['qtd']}x 🍫 {doce}\n")
        except InvalidToken:
            falhas += 1

    if falhas > 0:
        box.insert(tk.END, f"\n⚠️ {falhas} item(ns) não puderam ser descriptografados (chave diferente ou dados antigos).\n")

def limpar_tudo():
    if messagebox.askyesno("Confirmação", "Deseja realmente apagar TODOS os registros do banco?"):
        try:
            resultado = col.delete_many({})
            messagebox.showinfo("🧹 Limpo", f"{resultado.deleted_count} registro(s) removido(s) com sucesso!")
            box.delete("1.0", tk.END)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao limpar o banco:\n{e}")

# --- NOVA FUNÇÃO: Recuperar dados antigos ---
def recuperar_dados_antigos():
    caminho = filedialog.askopenfilename(
        title="Selecione o arquivo de chave antiga (.key)",
        filetypes=[("Arquivo de chave", "*.key"), ("Todos os arquivos", "*.*")]
    )
    if not caminho:
        return

    try:
        with open(caminho, "rb") as f:
            old_key = f.read()
        old_cipher = Fernet(old_key)
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao carregar chave antiga:\n{e}")
        return

    docs = list(col.find())
    recuperados = 0

    for d in docs:
        try:
            doce = old_cipher.decrypt(d["doce"].encode()).decode()
            novo_enc = cipher.encrypt(doce.encode()).decode()
            col.update_one({"_id": d["_id"]}, {"$set": {"doce": novo_enc}})
            recuperados += 1
        except InvalidToken:
            continue
        except Exception as e:
            print(f"Erro em {d.get('nome')}: {e}")

    if recuperados > 0:
        messagebox.showinfo("♻️ Recuperação Concluída", f"{recuperados} registro(s) foram recuperados com sucesso!")
    else:
        messagebox.showwarning("⚠️ Nenhum Recuperado", "Nenhum registro pôde ser recuperado com essa chave.")

# --- Interface Tkinter ---
app = tk.Tk()
app.title("💾 Registro de Itens")
app.geometry("600x580")
bg, fg = "#ff7b00", "#4b0082"
app.configure(bg=bg)

tk.Label(app, text="📋 Candy Bank", font=("Comic Sans MS", 20, "bold"), bg=bg, fg=fg).pack(pady=10)

frame = tk.Frame(app, bg=bg)
frame.pack(pady=10)

tk.Label(frame, text="👤 Nome:", bg=bg, fg=fg).grid(row=0, column=0)
in_nome = tk.Entry(frame); in_nome.grid(row=0, column=1)

tk.Label(frame, text="🍫 Item:", bg=bg, fg=fg).grid(row=1, column=0)
in_doce = tk.Entry(frame); in_doce.grid(row=1, column=1)

tk.Label(frame, text="🔢 Quantidade:", bg=bg, fg=fg).grid(row=2, column=0)
in_qtd = tk.Entry(frame); in_qtd.grid(row=2, column=1)

# --- Botões ---
f_btn = tk.Frame(app, bg=bg)
f_btn.pack(pady=10)

tk.Button(f_btn, text="💾 Registrar", bg="#ffcf48", fg=fg, command=add_doce).grid(row=0, column=0, padx=8)
tk.Button(f_btn, text="🔐 Ver Criptografados", bg="#e74f4f", fg=fg, command=ver_enc).grid(row=0, column=1, padx=8)
tk.Button(f_btn, text="🔓 Ver Descriptografados", bg="#69ff55", fg=fg, command=ver_dec).grid(row=0, column=2, padx=8)
tk.Button(f_btn, text="🗑️ Limpar Tudo", bg="#ff5555", fg="white", command=limpar_tudo).grid(row=1, column=0, pady=8)
tk.Button(f_btn, text="♻️ Recuperar Dados Antigos", bg="#55b0ff", fg="white", command=recuperar_dados_antigos).grid(row=1, column=2, pady=8)

# --- Caixa de exibição ---
box = tk.Text(app, height=15, width=70, bg="#fff4e1", fg=fg, font=("Courier New", 10))
box.pack(pady=10)

tk.Label(app, text=f"🧩 Chave atual: {key.decode()}", bg=bg, fg=fg, font=("Courier", 8)).pack()

app.mainloop()
