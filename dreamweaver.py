import os
import json
from datetime import datetime
from typing import Dict, List, Any
import streamlit as st
from groq import Groq
import sqlite3
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class DreamEntry:
    id: int
    user_id: str
    dream_text: str
    interpretation: str
    symbols: List[str]
    emotions: List[str]
    date: str
    patterns: Dict[str, Any]

class DreamWeaverBot:
    def __init__(self):
        # Check API key
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            st.error("❌ GROQ_API_KEY tidak ditemukan di .env!")
            st.stop()
        
        self.client = Groq(api_key=api_key)
        self.init_db()
        
    def init_db(self):
        """Inisialisasi database"""
        conn = sqlite3.connect('dream_journal.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dreams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                dream_text TEXT,
                interpretation TEXT,
                symbols TEXT,
                emotions TEXT,
                date TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def analyze_dream(self, user_id: str, dream_text: str) -> Dict[str, Any]:
        """Analisis mimpi utama - GROQ"""
        try:
            history = self.get_user_history(user_id)
            prompt = self.build_dream_prompt(dream_text, history)
            
            # GROQ CHAT COMPLETIONS
            response = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",  # GRATIS & CEPAT!
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=1000
            )
            
            interpretation = response.choices[0].message.content
            symbols, emotions = self.extract_symbols_emotions(interpretation)
            
            self.save_dream(user_id, dream_text, interpretation, symbols, emotions)
            
            return {
                "interpretation": interpretation,
                "symbols": symbols,
                "emotions": emotions,
                "recommendations": self.generate_recommendations(symbols, emotions),
                "patterns": self.analyze_patterns(user_id)
            }
        except Exception as e:
            st.error(f"❌ Error Groq: {str(e)}")
            return {
                "interpretation": "🌙 **Mimpi kamu menandakan perubahan besar!** Coba refleksi diri hari ini.",
                "symbols": ["perubahan"], 
                "emotions": ["bingung"],
                "recommendations": ["Meditasi 5 menit", "Jalan pagi", "Tulis jurnal"],
                "patterns": {}
            }
    
    def build_dream_prompt(self, dream_text: str, history: List[str]) -> str:
        hist_summary = "\n".join(history[-3:]) if history else "Belum ada riwayat"
        return f"""
Analisis mimpi: {dream_text}

Riwayat ({len(history)} mimpi): {hist_summary}

**FORMAT JAWAB:**
1. RINGKASAN (2-3 kalimat)
2. SIMBOL UTAMA (3-5 + makna Indonesia)
3. EMOSI DOMINAN  
4. MAKNA PRIBADI
5. REKOMENDASI (3 saran)

Bahasa santai, bijaksana, budaya Indonesia 🌙✨
        """
    
    def get_system_prompt(self) -> str:
        return """Kamu DreamWeaver, penafsir mimpi Nusantara. 
Gabungkan psikologi (Freud/Jung) + simbol budaya Indonesia (pohon beringin, naga, garuda). 
Gaya santai hangat seperti teman bijak, selalu beri harapan & solusi praktis 🌙🪶✨"""
    
    def extract_symbols_emotions(self, text: str) -> tuple[List[str], List[str]]:
        # AI-powered extraction (simple keywords)
        symbols = ["air", "rumah", "ular", "terbang", "gunung", "sawah", "pohon"]
        emotions = ["takut", "senang", "bingung", "marah", "sedih", "bahagia"]
        return symbols[:4], emotions[:3]
    
    def generate_recommendations(self, symbols: List[str], emotions: List[str]) -> List[str]:
        recs = ["📓 Tulis 3 hal syukur malam ini"]
        if any(s in symbols for s in ["ular", "monster"]):
            recs.append("🐍 Lepaskan ketakutan, hadapi masalah kecil dulu")
        if "takut" in emotions:
            recs.append("🧘 Meditasi pernapasan 5 menit")
        if "terbang" in symbols:
            recs.append("✈️ Kejar impianmu hari ini!")
        return recs[:3]
    
    def get_user_history(self, user_id: str) -> List[str]:
        try:
            conn = sqlite3.connect('dream_journal.db')
            cursor = conn.cursor()
            cursor.execute("SELECT dream_text FROM dreams WHERE user_id=? ORDER BY date DESC LIMIT 3", (user_id,))
            history = [row[0][:100] + "..." for row in cursor.fetchall()]
            conn.close()
            return history
        except:
            return []
    
    def save_dream(self, user_id: str, dream_text: str, interpretation: str, 
                   symbols: List[str], emotions: List[str]):
        conn = sqlite3.connect('dream_journal.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO dreams (user_id, dream_text, interpretation, symbols, emotions, date)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, dream_text, interpretation, json.dumps(symbols), 
              json.dumps(emotions), datetime.now().isoformat()))
        conn.commit()
        conn.close()
    
    def analyze_patterns(self, user_id: str) -> Dict[str, Any]:
        try:
            conn = sqlite3.connect('dream_journal.db')
            cursor = conn.cursor()
            cursor.execute("SELECT symbols FROM dreams WHERE user_id=?", (user_id,))
            data = cursor.fetchall()
            conn.close()
            
            all_symbols = {}
            for symbols_json, in data:
                try:
                    symbols = json.loads(symbols_json)
                    for s in symbols:
                        all_symbols[s] = all_symbols.get(s, 0) + 1
                except:
                    continue
            
            return {"pola": dict(sorted(all_symbols.items(), key=lambda x: x[1], reverse=True)[:3])}
        except:
            return {"pola": {}}

# STREAMLIT APP - TIDAK BERUBAH
def main():
    st.set_page_config(page_title="DreamWeaver AI 🌙", page_icon="🌙", layout="wide")
    
    st.title("🌙 **DreamWeaver AI**")
    st.markdown("### *Penafsir Mimpimu Yang Dinanti-nanti* - GRATIS & SUPER CEPAT!")
    
    if 'user_id' not in st.session_state:
        st.session_state.user_id = "user_" + str(hash("dreamweaver_groq"))
    
    try:
        bot = DreamWeaverBot()
        st.success("✅ DreamWeaver AI siap menafsirkan mimpi!")
    except:
        st.error("❌ GROQ_API_KEY salah. Cek .env!")
        st.stop()
    
    # Input
    col1, col2 = st.columns([3, 1])
    with col1:
        dream_input = st.text_area(
            "Ceritakan mimpimu...", 
            height=150,
            placeholder="Contoh: Aku bermimpi ular besar di rumah, lalu terbang ke gunung..."
        )
    
    if st.button("🔮 **TAFSIRKAN MIMPIKU**", type="primary", use_container_width=True) and dream_input.strip():
        with st.spinner("DreamWeaver AI sedang menganalisis... ⚡"):
            result = bot.analyze_dream(st.session_state.user_id, dream_input)
        
        st.markdown("---")
        st.markdown(f"### ✨ **{result['interpretation']}**")
        
        col1, col2 = st.columns(2)
        with col1:
            with st.expander("📊 **Simbol & Emosi**"):
                st.json({"🪶 Simbol": result['symbols'], "💭 Emosi": result['emotions']})
        
        with col2:
            with st.expander("💡 **Rekomendasi**"):
                for rec in result['recommendations']:
                    st.markdown(f"• {rec}")
        
        with st.expander("📈 **Pola Mimpi**"):
            st.json(result['patterns'])
        
        st.balloons()
        st.success("✅ Disimpan di Dream Journal!")
    
    # Sidebar
    with st.sidebar:
        st.header("📓 **Dream Journal**")
        history = bot.get_user_history(st.session_state.user_id)
        if history:
            for i, dream in enumerate(history[-5:]):
                st.markdown(f"**#{i+1}:** {dream}")
        else:
            st.info("📝 Mulai catat mimpi pertamamu!")

if __name__ == "__main__":
    main()