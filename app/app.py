import os
import sys
import requests
import streamlit as st
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'model'))
from groq_router import route_query, explain_results

load_dotenv()

FASTAPI_URL = "http://127.0.0.1:8000"

st.title("🎬 Movie Recommendation System")
st.subheader("Ask anything — powered by TF-IDF, Neo4j & Groq")

user_input = st.text_input("What kind of movie are you looking for?", 
                            placeholder="e.g. movies like Inception, or movies by the same director as The Dark Knight")

if st.button("Search"):
    if not user_input:
        st.warning("Please enter a question first.")
    else:
        with st.spinner("Finding recommendations..."):
            
            # Step 1 — Groq decides which system to use
            route = route_query(user_input)
            st.info(f"🔍 Routing to: **{'Content Similarity (TF-IDF)' if route['type'] == 'tfidf' else 'Graph Database (Neo4j Cypher)'}**")

            # Step 2 — Call the right FastAPI endpoint
            if route["type"] == "tfidf":
                movie = route.get("movie", user_input)
                response = requests.get(f"{FASTAPI_URL}/recommend/content/{movie}")

                try:
                    data = response.json()
                except Exception as e:
                    st.error(f"JSON Error: {e}")
                    st.write(response.text)
                    st.stop()
                recommendations = data.get("recommendations", [])

            elif route["type"] == "cypher":
                query = route.get("query", "")
                response = requests.post(f"{FASTAPI_URL}/query", json={"query": query})
                data = response.json()
                recommendations = data.get("results", [])

            # Step 3 — Display recommendations
            st.subheader("🎥 Recommended Movies:")
            for i, movie in enumerate(recommendations, 1):
                st.write(f"{i}. {movie}")

            # Step 4 — Groq explains why
            st.subheader("💡 Why these movies?")
            explanation = explain_results(user_input, recommendations, route["type"])
            st.write(explanation)