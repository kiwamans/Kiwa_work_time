import tkinter as tk

def on_click():
    text = entry.get()
    label.config(text=f"Ты ввёл: {text}")

root_minutes = tk.Tk()
root_minutes.title("Подсчёт времени работы")

entry = tk.Entry(root_minutes)
entry.pack()

button = tk.Button(root_minutes, text="Показать", command=on_click)
button.pack()

button = tk.Button(root_minutes, text="Показать", command=on_click)
button.pack()

label = tk.Label(root_minutes, text="")
label.pack()

root_minutes.mainloop()