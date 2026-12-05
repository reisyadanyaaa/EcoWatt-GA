"""EcoWatt GA: manual measurements and adjustable scheduling, no external dataset."""
import io
import html
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from optimizer import metrics, run_ga, brute_force

st.set_page_config(page_title='EcoWatt GA | Smart Energy Planner', page_icon='⚡', layout='wide')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
html,body,[data-testid="stApp"]{font-family:'DM Sans',sans-serif;}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 85% 0%,#183963 0%,transparent 40%),radial-gradient(ellipse at 10% 60%,#0b2e42 0%,transparent 45%),#080f23;color:#ebf3ff;}
[data-testid="stHeader"]{background:#080f23bb;backdrop-filter:blur(12px);}
section[data-testid="stSidebar"]{background:#0b1731;border-right:1px solid #2a466a;}
.main .block-container{max-width:1280px;padding-top:2rem;}
h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;color:#f1f7ff!important;letter-spacing:-.03em;}
[data-testid="stMetric"]{background:linear-gradient(140deg,#142c53,#101e3b);border:1px solid #2b4669;border-radius:18px;padding:18px;}
[data-testid="stMetricValue"]{color:#9ceeff;}
.stButton>button[kind="primary"]{background:linear-gradient(110deg,#3de0e8,#7897fc);color:#071526;font-weight:800;border:0;border-radius:12px;transition:transform .2s,box-shadow .2s;}
.stButton>button[kind="primary"]:hover{transform:translateY(-2px);box-shadow:0 9px 28px #32cce34b;}
[data-testid="stDataFrame"]{border:1px solid #284365;border-radius:12px;}
.hero{position:relative;overflow:hidden;background:linear-gradient(120deg,#132b53,#0d2043 60%,#123a59);border:1px solid #315980;border-radius:25px;padding:38px 38px 34px;margin-bottom:24px;animation:rise .7s ease both;}
.hero:before{content:"";position:absolute;right:-70px;top:-130px;width:400px;height:400px;background:radial-gradient(circle,#45d7ee57,transparent 65%);border-radius:50%;animation:float 9s ease-in-out infinite alternate;pointer-events:none;}
.hero h1{font-size:clamp(2.3rem,5vw,3.8rem)!important;line-height:1.05!important;margin:10px 0 14px;}
.hero h1 span{color:#66e7f3;}
.hero p{max-width:690px;color:#c1d5ef;line-height:1.7;}
.tag{color:#6be6ee!important;letter-spacing:.18em;font-weight:800;font-size:12px;}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px;}
.pills span{padding:7px 12px;border:1px solid #3f6486;border-radius:99px;background:#22456a88;font-size:12px;color:#d8eafd;}
.panel{background:#12294b;border:1px solid #294768;border-radius:16px;padding:16px 20px;margin:14px 0;color:#cfe0f3;}
@keyframes float{from{transform:translate(-30px,5px) scale(.95)}to{transform:translate(30px,-20px) scale(1.1)}}
@keyframes rise{from{opacity:0;transform:translateY(15px)}to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}
</style>''',unsafe_allow_html=True)

st.markdown('''<div class="hero"><div class="tag">⚡ PENGATUR JADWAL LISTRIK RUMAH</div>
<h1>EcoWatt <span>GA.</span></h1><p>Masukkan alat listrik yang sering kamu pakai. Website ini akan menyarankan jam pemakaian agar alat berdaya besar tidak terlalu banyak menyala bersamaan. Kamu tidak perlu mengunggah dataset atau memasang sensor.</p>
<div class="pills"><span>✦ Isi sendiri data alat</span><span>◉ Rekomendasi jam pemakaian</span><span>↘ Kurangi daya bersamaan</span><span>◇ Tanpa sensor</span></div></div>''',unsafe_allow_html=True)

st.markdown('## 1. Isi daftar alat listrik di rumah')
st.info('**Cara isi:** Ubah contoh alat di tabel sesuai alat di rumahmu. Isi daya (Watt) dari label alat, berapa jam dipakai, jam yang biasa dipilih, dan kapan alat boleh mulai. Contoh di bawah **bukan data rumahmu**.')
initial=pd.DataFrame([
    {'Perangkat':'Mesin cuci','Daya (W)':500,'Durasi (jam)':2,'Jam biasa dipakai':8,'Boleh mulai dari':6,'Boleh mulai sampai':17},
    {'Perangkat':'Setrika','Daya (W)':350,'Durasi (jam)':2,'Jam biasa dipakai':9,'Boleh mulai dari':7,'Boleh mulai sampai':18},
    {'Perangkat':'Rice cooker','Daya (W)':300,'Durasi (jam)':1,'Jam biasa dipakai':7,'Boleh mulai dari':6,'Boleh mulai sampai':11},
    {'Perangkat':'Pompa air','Daya (W)':250,'Durasi (jam)':1,'Jam biasa dipakai':8,'Boleh mulai dari':6,'Boleh mulai sampai':20},
])
if 'rows' not in st.session_state: st.session_state.rows=initial
edited=st.data_editor(st.session_state.rows,num_rows='dynamic',hide_index=True,use_container_width=True,key='device_editor',column_config={
    'Perangkat':st.column_config.TextColumn('Nama alat',help='Contoh: mesin cuci, setrika, pompa air.',required=True),
    'Daya (W)':st.column_config.NumberColumn('Daya listrik (Watt)',help='Lihat angka Watt/W pada label alat. Contoh: 500 W.',min_value=1,max_value=20000,step=10,required=True),
    'Durasi (jam)':st.column_config.NumberColumn('Lama dipakai (jam)',help='Berapa jam alat menyala sekali digunakan? Contoh: 2 jam.',min_value=1,max_value=24,step=1,required=True),
    'Jam biasa dipakai':st.column_config.NumberColumn('Biasanya mulai jam',help='Contoh: isi 8 untuk pukul 08.00. Gunakan format 0 sampai 23.',min_value=0,max_value=23,step=1,required=True),
    'Boleh mulai dari':st.column_config.NumberColumn('Paling cepat mulai jam',help='Jam paling pagi alat boleh mulai. Contoh 6 = 06.00.',min_value=0,max_value=23,step=1,required=True),
    'Boleh mulai sampai':st.column_config.NumberColumn('Paling lambat mulai jam',help='Batas untuk MULAI, bukan jam selesai. Contoh 17 = boleh mulai paling lambat 17.00.',min_value=0,max_value=23,step=1,required=True),
})
st.caption('**Contoh:** Mesin cuci 500 W dipakai 2 jam, biasanya mulai 08.00, boleh mulai antara 06.00–17.00. Klik baris kosong untuk tambah alat. Batas terakhir adalah jam **mulai**, bukan jam selesai. Semua pemakaian harus selesai sebelum pukul 24.00.')

with st.sidebar:
    st.markdown('### ⚙️ Pengaturan rumah')
    base_w=st.number_input('Perkiraan daya alat yang selalu menyala (Watt)',min_value=0,max_value=10000,value=150,step=25,help='Jumlah perkiraan Watt dari kulkas, lampu, router, dll. yang tetap menyala. Jangan masukkan lagi di tabel supaya tidak dihitung dua kali.')
    cap=st.number_input('Batas daya yang ingin dijaga (Watt)',min_value=100,max_value=20000,value=2200,step=100)
    st.caption('Misalnya isi 1300 jika kamu ingin total daya alat yang menyala tidak melampaui 1.300 W.')
    with st.expander('🔧 Pengaturan lanjutan (boleh dibiarkan bawaan)'):
        st.caption('Ini pengaturan cara komputer mencari jadwal. Kamu tidak perlu mengubahnya untuk penggunaan biasa.')
        comfort=st.slider('Seberapa penting menjaga jam kebiasaan?',0.0,2.0,0.1,0.05,help='Makin besar, komputer makin enggan memindahkan jam dari jadwal biasanya.')
        pop=st.slider('Jumlah contoh jadwal yang dicoba',10,150,40,10,help='Disebut populasi dalam Algoritma Genetika.')
        gens=st.slider('Berapa kali jadwal diperbaiki',10,300,80,10,help='Disebut generasi dalam Algoritma Genetika.')
        mutation=st.slider('Peluang mengubah jam secara acak',0.01,0.5,0.15,0.01,help='Disebut mutation rate.')
        crossover=st.slider('Peluang menggabungkan dua jadwal',0.1,1.0,0.85,0.05,help='Disebut crossover rate.')
        seed=st.number_input('Angka acak untuk mengulang hasil',0,999999,42,help='Random seed: biarkan sama agar percobaan bisa diulang.')
    st.info('Website hanya memberi rekomendasi jadwal. Alat listrik tidak dinyalakan atau dimatikan otomatis.')

errors=[]; devices=[]
if edited.empty: errors.append('Tambahkan minimal satu perangkat.')
for i,row in edited.iterrows():
    try:
        name=str(row['Perangkat']).strip()
        if not name or name.lower()=='nan': raise ValueError('nama perangkat kosong')
        power=float(row['Daya (W)']); duration=int(row['Durasi (jam)'])
        pref=int(row['Jam biasa dipakai']); earliest=int(row['Boleh mulai dari']); latest=int(row['Boleh mulai sampai'])
        if power<=0: raise ValueError('daya harus positif')
        if duration<1 or duration>24: raise ValueError('durasi harus 1–24 jam')
        if not (0<=earliest<=latest<=24-duration): raise ValueError('periksa rentang jam; alat harus selesai sebelum pukul 24.00')
        if not earliest<=pref<=latest: raise ValueError('jam biasanya dipakai harus berada di antara jam paling cepat dan paling lambat')
        devices.append({'name':name,'power':power,'duration':duration,'preferred':pref,'earliest':earliest,'latest':latest})
    except (KeyError,ValueError,TypeError,OverflowError) as ex:
        errors.append(f'Baris {i+1}: {ex}')

if errors:
    st.error('Perbaiki tabel sebelum optimasi:\n\n'+'\n\n'.join('• '+e for e in errors))
    st.stop()

base=np.full(24,float(base_w))
preferred=[d['preferred'] for d in devices]
baseline=metrics(base,devices,preferred,int(cap),float(comfort))

st.markdown('## 2. Lihat kondisi sebelum jadwal diatur')
c1,c2,c3,c4=st.columns(4)
c1.metric('Jumlah perangkat',len(devices))
c2.metric('Daya tertinggi saat bersamaan',f"{baseline['peak_w']:,.0f} W")
c3.metric('Batas daya pilihanmu',f'{cap:,} W')
c4.metric('Perkiraan energi per hari',f"{baseline['total_kwh']:.2f} kWh")
st.markdown('<div class="panel">💡 <b>Apa yang dicari komputer?</b> Jam mulai untuk setiap alat supaya tidak terlalu banyak alat menyala bersamaan, sebisa mungkin tetap dekat dengan kebiasaanmu. <b>Memindahkan jam saja tidak otomatis mengurangi kWh atau tagihan listrik.</b></div>',unsafe_allow_html=True)

signature=(tuple((d['name'],d['power'],d['duration'],d['preferred'],d['earliest'],d['latest']) for d in devices),base_w,cap,comfort,pop,gens,mutation,crossover,seed)
if st.button('⚡ Cari jadwal listrik yang lebih baik',type='primary',use_container_width=True):
    with st.spinner('Sedang mencoba banyak susunan jam pemakaian...'):
        starts,result,history,elapsed=run_ga(base,devices,pop_size=pop,generations=gens,mutation=mutation,crossover=crossover,capacity=cap,seed=seed,comfort_weight=comfort)
    st.session_state.result={'signature':signature,'starts':starts,'result':result,'history':history,'elapsed':elapsed}

saved=st.session_state.get('result')
if saved and saved['signature']!=signature:
    st.warning('Input telah berubah. Klik tombol optimasi lagi untuk memperbarui hasil.')
elif saved:
    result=saved['result']; starts=saved['starts']; history=saved['history']; elapsed=saved['elapsed']
    st.markdown('## 3. Rekomendasi jadwal untuk rumahmu')
    a,b,c,d=st.columns(4)
    a.metric('Daya tertinggi sebelum',f"{baseline['peak_w']:,.0f} W")
    b.metric('Daya tertinggi sesudah',f"{result['peak_w']:,.0f} W",delta=f"{baseline['peak_w']-result['peak_w']:,.0f} W lebih rendah",delta_color='normal')
    improvement=(baseline['peak_w']-result['peak_w'])/baseline['peak_w']*100 if baseline['peak_w'] else 0
    c.metric('Penurunan daya puncak',f'{improvement:.1f}%')
    d.metric('Lama proses',f'{elapsed:.2f} s')
    st.caption(f"Total kelebihan daya sepanjang jam pengamatan (W × jam): sebelum {baseline['overload_wh_equivalent']:,.1f} → sesudah {result['overload_wh_equivalent']:,.1f}.")
    with st.expander('📚 Untuk laporan: nilai fitness dan ukuran evaluasi'):
        st.write(f"**Nilai fitness akhir:** {result['fitness']:,.2f} (lebih kecil berarti lebih baik). Angka ini menggabungkan daya tertinggi, kelebihan batas daya, dan perubahan dari jam biasa.")
        st.write('Kelebihan daya (W × jam) adalah jumlah selisih di atas batas daya pada tiap slot 1 jam; bukan pengukuran konsumsi listrik nyata.')
    hours=pd.DataFrame({'Jam':np.arange(24),'Sebelum AG':baseline['profile'],'Sesudah AG':result['profile'],'Batas daya':np.full(24,cap)})
    h1,h2=st.tabs(['📈 Daya listrik sebelum dan sesudah','🧬 Perkembangan pencarian jadwal'])
    with h1:
        data=hours.melt('Jam',var_name='Seri',value_name='Daya (W)')
        plot=alt.Chart(data).mark_line(point=True,strokeWidth=2.5).encode(x=alt.X('Jam:Q',axis=alt.Axis(tickMinStep=1)),y=alt.Y('Daya (W):Q'),color=alt.Color('Seri:N',scale=alt.Scale(domain=['Sebelum AG','Sesudah AG','Batas daya'],range=['#8495ff','#50e2da','#ffb66b'])),tooltip=['Jam','Seri','Daya (W)']).properties(height=330)
        st.altair_chart(plot,use_container_width=True)
    with h2:
        st.line_chart(pd.DataFrame(history).set_index('generasi')['fitness_terbaik'])
    rows=[]
    for d,after in zip(devices,starts):
        rows.append({'Perangkat':d['name'],'Daya (W)':d['power'],'Durasi (jam)':d['duration'],'Jam biasa':f"{d['preferred']:02d}.00",'Mulai disarankan':f'{after:02d}.00','Perkiraan selesai':f"{after+d['duration']:02d}.00"})
    scheduled=pd.DataFrame(rows)
    st.markdown('### 🕓 Jam yang disarankan untuk tiap alat')
    st.caption('Jam yang ditampilkan adalah rekomendasi, bukan jadwal otomatis. Kamu tetap memutuskan kapan alat digunakan.')
    st.dataframe(scheduled,hide_index=True,use_container_width=True)
    e1,e2=st.columns(2)
    with e1: st.download_button('⬇️ Unduh jadwal CSV',scheduled.to_csv(index=False).encode('utf-8-sig'),'ecowatt_jadwal.csv','text/csv',use_container_width=True)
    with e2: st.download_button('⬇️ Unduh riwayat perbaikan jadwal',pd.DataFrame(history).to_csv(index=False).encode('utf-8-sig'),'ecowatt_fitness.csv','text/csv',use_container_width=True)
    with st.expander('🔎 Khusus penelitian: bandingkan dengan hasil paling optimal (kasus kecil)'):
        if st.button('Hitung semua kemungkinan jadwal (maksimal 300.000)'):
            brute,cases=brute_force(base,devices,capacity=cap,max_cases=300000,comfort_weight=comfort)
            if brute is None: st.info(f'Ada {cases:,} kombinasi. Terlalu banyak untuk uji eksak sederhana.')
            else: st.success(f'Fitness AG: {result["fitness"]:.2f} | Fitness eksak: {brute[1]:.2f} | Selisih: {result["fitness"]-brute[1]:.2f} | Kombinasi: {cases:,}')
else:
    st.info('Sesuaikan daftar alat di atas, lalu klik **Cari jadwal listrik yang lebih baik** untuk melihat hasilnya.')

st.divider()
st.caption('EcoWatt GA — Alat bantu perencanaan, bukan pengukuran IoT real-time atau pengendali listrik. Angka Watt berdasarkan input pengguna. Tetap ikuti petunjuk keselamatan setiap alat, dan jangan jadwalkan ulang perangkat yang harus menyala terus-menerus.')
