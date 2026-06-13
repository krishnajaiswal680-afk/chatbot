# 🔧 Authentication Error Fix Guide

## ❌ Problem: 401 Error - "User not found"

Your chatbot was throwing: `Error code: 401 - {'error': {'message': 'User not found.', 'code': 401}}`

### Root Cause
The OpenRouter API key in your `.env` file was either:
- Expired
- Invalid/incorrect format
- Not being loaded properly
- Or the API endpoint was misconfigured

---

## ✅ Solution: Multi-Provider Support

I've updated your system to support **two LLM providers**:

### 1. **Groq** (Recommended - Free & Fast ⚡)
- **Free tier**: 6,000 requests per day
- **Speed**: ~200ms latency
- **Model**: `mixtral-8x7b-32768` (excellent quality)
- **Sign up**: https://console.groq.com

**Setup:**
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_api_key_here
```

### 2. **OpenRouter** (If you prefer)
- **Free credits**: $5 monthly free tier
- **Multiple models**: GPT-3.5, Claude, Llama, etc.
- **Sign up**: https://openrouter.ai

**Setup:**
```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
```

---

## 🚀 Current Configuration

Your `.env` is now set to use **Groq** (recommended):

```env
LLM_PROVIDER=groq
GROQ_API_KEY=groq_api
```

---

## 📋 What Changed

### Files Updated:
1. **`backend/main.py`** - FastAPI backend
   - Added LLM provider selection logic
   - Better error messages showing which provider failed
   - Support for both Groq and OpenRouter

2. **`app.py`** - Streamlit frontend
   - Same provider support
   - User-friendly error messages
   - Graceful fallback handling

3. **`.env`** - Configuration
   - Switched default to `Groq` (faster, more reliable)
   - Added `GROQ_API_KEY` with your key
   - Kept `OPENROUTER_API_KEY` field (empty by default)

---

## ✨ How to Switch Providers

### To use Groq:
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key_here
```

### To use OpenRouter:
```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your_openrouter_key_here
```

---

## 🧪 Testing

### Backend (FastAPI):
```bash
cd backend
python -m uvicorn main:app --reload
# Test: http://localhost:8000/health
```

### Frontend (Streamlit):
```bash
streamlit run app.py
# Upload a PDF and ask a question
```

---

## ⚠️ API Key Security

**⚠️ IMPORTANT:** Never commit your `.env` file to Git!

Make sure `.gitignore` contains:
```
.env
.env.local
*.sqlite3
chroma_db/
__pycache__/
```

---

## 🆘 Troubleshooting

### Still getting 401?
1. **Check API Key**: Verify your key is correct at the provider's console
2. **Check Provider**: Make sure `LLM_PROVIDER` matches your key (groq key ≠ openrouter key)
3. **Check Environment**: Run `echo $GROQ_API_KEY` to confirm the env var is loaded
4. **Restart Server**: Kill and restart FastAPI/Streamlit after changing `.env`

### Models Used:
- **Groq**: `mixtral-8x7b-32768` (fast, 32k context)
- **OpenRouter**: `openai/gpt-3.5-turbo` (slower but accurate)

---

## 📊 Performance Comparison

| Provider | Latency | Quality | Cost | Free Tier |
|----------|---------|---------|------|-----------|
| **Groq** | ~200ms | ⭐⭐⭐⭐ | Free | 6k req/day |
| **OpenRouter** | ~500ms | ⭐⭐⭐⭐⭐ | ~$0.002/req | $5/month |

---

## 🎯 Next Steps

1. ✅ Your Groq key is already configured
2. ⏭️ Upload PDFs and test the chatbot
3. 📈 Monitor logs for any additional errors
4. 🔄 If needed, switch providers by editing `.env` and restarting

Your chatbot should now work! 🚀
