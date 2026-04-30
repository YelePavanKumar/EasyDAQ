import tkinter as tk
import random

class EmojiBattery(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        self.battery_display = tk.Label(self, text="", font=("Consolas", 14), justify="center")
        self.battery_display.pack()

        self.update_battery()

    def update_battery(self):
        percent = random.randint(0, 100)

        # Determine number of filled blocks (5 total)
        filled_blocks = int(percent / 20)
        battery_icon = "🔌" if percent < 100 and random.choice([True, False]) else "🔋"
        if percent <= 10:
            battery_icon = "🪫"

        # Build vertical battery from blocks
        battery_blocks = ""
        battery_blocks += battery_icon + "\n"
        for i in range(5):
            if i < 5 - filled_blocks:
                battery_blocks += "░\n"
            else:
                battery_blocks += "▓\n"

        battery_blocks += f"{percent}%"
        self.battery_display.config(text=battery_blocks)

        self.after(10000, self.update_battery)

# Example usage
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Emoji Battery")
    root.geometry("100x200")

    battery = EmojiBattery(root)
    battery.pack(pady=10)

    root.mainloop()
