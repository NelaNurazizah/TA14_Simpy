import streamlit as st
import simpy
import random
import pandas as pd
import matplotlib.pyplot as plt

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="Simulasi Server KRS", layout="wide")

st.title("🎓 Simulasi Antrean Server Web Akademik (KRS)")
st.markdown("""
Aplikasi ini mensimulasikan beban kerja server saat pengisian KRS. 
Kita menggunakan metode **Discrete Event Simulation (DES)** dengan **SimPy** untuk membandingkan kinerja dua skenario.
""")

# --- SIDEBAR: PARAMETER INPUT ---
st.sidebar.header("⚙️ Konfigurasi Skenario B (Eksperimen)")

# Parameter yang bisa diubah user (What-If Analysis)
num_threads_b = st.sidebar.slider("Jumlah Thread Server (Skenario B)", min_value=1, max_value=10, value=5)
arrival_interval = st.sidebar.slider("Rata-rata Kedatangan Request (detik)", 1.0, 5.0, 2.0)
sim_time = st.sidebar.number_input("Durasi Simulasi (detik)", value=1000)

st.sidebar.markdown("---")
st.sidebar.info("**Catatan:**\nSkenario A (Baseline) dikunci pada **3 Thread** sebagai pembanding.")

# --- CORE SIMULATION ENGINE ---
# (Logika sama persis dengan kode sebelumnya, dibungkus fungsi)

MIN_SERVICE = 3  # Waktu layanan min (detik)
MAX_SERVICE = 6  # Waktu layanan max (detik)

def run_simulation(capacity, avg_arrival, duration, scenario_name):
    records = []
    
    def request_process(env, name, server):
        arrival = env.now
        with server.request() as req:
            yield req
            start = env.now
            waiting_time = start - arrival
            
            # Service Time (Uniform)
            service_duration = random.uniform(MIN_SERVICE, MAX_SERVICE)
            yield env.timeout(service_duration)
            
            finish = env.now
            system_time = finish - arrival
            
            records.append({
                "Scenario": scenario_name,
                "request_id": name,
                "arrival_time": arrival,
                "waiting_time": waiting_time,
                "system_time": system_time
            })

    def request_generator(env, server):
        i = 0
        while True:
            i += 1
            env.process(request_process(env, f"Req {i}", server))
            # Inter-arrival (Exponential)
            inter_arrival = random.expovariate(1.0 / avg_arrival)
            yield env.timeout(inter_arrival)

    random.seed(42) # Seed tetap agar hasil konsisten
    env = simpy.Environment()
    server = simpy.Resource(env, capacity=capacity)
    env.process(request_generator(env, server))
    env.run(until=duration)
    
    return pd.DataFrame(records)

# --- TOMBOL EKSEKUSI ---
if st.button("🚀 Jalankan Simulasi"):
    
    with st.spinner('Sedang menghitung simulasi...'):
        # 1. Jalankan Skenario A (Baseline: 3 Thread) - Hardcoded sesuai TP
        df_A = run_simulation(3, arrival_interval, sim_time, "Skenario A (3 Thread)")
        
        # 2. Jalankan Skenario B (Eksperimen User)
        df_B = run_simulation(num_threads_b, arrival_interval, sim_time, f"Skenario B ({num_threads_b} Thread)")
        
        # Gabung Data
        all_data = pd.concat([df_A, df_B])
        
        # Hitung Metrik
        avg_wait_A = df_A['waiting_time'].mean()
        avg_wait_B = df_B['waiting_time'].mean()
        max_wait_A = df_A['waiting_time'].max()
        max_wait_B = df_B['waiting_time'].max()

    # --- TAMPILAN HASIL (METRIK UTAMA) ---
    st.subheader("📊 Hasil Perbandingan Kinerja")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Rata-rata Antrean (Skenario A)", f"{avg_wait_A:.2f} dtk")
    with col2:
        delta_color = "normal" if avg_wait_B > avg_wait_A else "inverse" # Hijau kalau turun
        st.metric("Rata-rata Antrean (Skenario B)", f"{avg_wait_B:.2f} dtk", 
                  delta=f"{avg_wait_B - avg_wait_A:.2f} dtk", delta_color=delta_color)
    with col3:
        st.metric("Efisiensi Waktu", f"{(1 - avg_wait_B/avg_wait_A)*100:.1f}%" if avg_wait_A > 0 else "N/A", 
                  "Penurunan Waktu Tunggu")

    # --- TAMPILAN GRAFIK ---
    
    tab1, tab2, tab3 = st.tabs(["📈 Grafik Line (Antrean)", "📊 Histogram (Distribusi)", "📋 Data Mentah"])
    
    with tab1:
        st.write("#### Perbandingan Antrean Seiring Waktu (50 Request Pertama)")
        limit = 50
        data_A_sample = df_A.iloc[:limit].reset_index(drop=True)
        data_B_sample = df_B.iloc[:limit].reset_index(drop=True)

        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(data_A_sample.index + 1, data_A_sample['waiting_time'], marker='o', color='#d62728', label='Skenario A (Baseline)', alpha=0.7)
        ax.plot(data_B_sample.index + 1, data_B_sample['waiting_time'], marker='x', color='#2ca02c', label=f'Skenario B ({num_threads_b} Thread)', alpha=0.9)
        ax.set_xlabel("Urutan Request Masuk")
        ax.set_ylabel("Waktu Tunggu (detik)")
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.5)
        st.pyplot(fig)
        st.caption("*Grafik menunjukkan antrean pada awal simulasi. Jika garis hijau rata di bawah, berarti tidak ada antrean.*")

    with tab2:
        st.write("#### Distribusi Frekuensi Waktu Tunggu")
        fig2, ax2 = plt.subplots(figsize=(10, 4))
        ax2.hist(df_A['waiting_time'], bins=20, alpha=0.5, color='red', label='Skenario A', edgecolor='black')
        ax2.hist(df_B['waiting_time'], bins=20, alpha=0.5, color='green', label='Skenario B', edgecolor='black')
        ax2.set_xlabel("Lama Waktu Tunggu (detik)")
        ax2.set_ylabel("Jumlah Request")
        ax2.legend()
        st.pyplot(fig2)

    with tab3:
        st.write("Data Hasil Simulasi (Gabungan):")
        st.dataframe(all_data)

else:
    st.info("👈 Silakan atur parameter di sebelah kiri, lalu klik tombol **'Jalankan Simulasi'**.")