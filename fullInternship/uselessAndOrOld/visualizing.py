import pandas as pd
import matplotlib.pyplot as plt

# CSV mit den Mittelwerten einlesen
df_results = pd.read_csv("video_averages_Inter4k.csv")

# Berechne den Gesamtdurchschnitt
overall_avg = df_results[['avg_E', 'avg_h', 'avg_L']].mean()

# Balkendiagramm pro Video
x = df_results['video']
width = 0.25

plt.figure(figsize=(15, 6))
plt.bar(x, df_results['avg_E'], width=width, label='E')
plt.bar([i + width for i in range(len(x))], df_results['avg_h'], width=width, label='h')
plt.bar([i + 2*width for i in range(len(x))], df_results['avg_L'], width=width, label='L')

plt.xticks([i + width for i in range(len(x))], x, rotation=90)
plt.xlabel('Video ID')
plt.ylabel('Durchschnittswerte')
plt.title('Inter4K Video-Komplexitätsanalyse (E, h, L)')
plt.legend()
plt.tight_layout()
plt.savefig("video_balkendiagramm.png")
plt.close()

# Gesamtdurchschnitt visualisieren
plt.figure(figsize=(5, 4))
plt.bar(['avg_E', 'avg_h', 'avg_L'], overall_avg.values, color=['blue', 'orange', 'green'])
plt.ylabel('Wert')
plt.title('Gesamtdurchschnitt über alle Videos')
plt.savefig("gesamt_durchschnitt.png")
plt.close()
