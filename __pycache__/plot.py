import pandas as pd

import matplotlib.pyplot as plt

 

# Load your CSV log

df = pd.read_csv('log.csv', names=['channel', 'timestamp', 'edge'])

 

# Filter for one channel if needed

df = df[df['channel'] == 'C1']

 

# Convert edge to logic level (1 for RISING, 0 for FALLING)

df['level'] = df['edge'].map({'RISING': 1, 'FALLING': 0})

 

# Build the waveform: alternate level at each edge

wave = []

time = []

current_level = 0

for i, row in df.iterrows():

    time.append(row['timestamp'])

    wave.append(current_level)

    current_level = row['level']

    time.append(row['timestamp'])

    wave.append(current_level)

 

plt.step(time, wave, where='post')

plt.xlabel('Timestamp (timer ticks)')

plt.ylabel('Logic Level (Voltage)')

plt.title('Reconstructed Digital Waveform')

plt.show()