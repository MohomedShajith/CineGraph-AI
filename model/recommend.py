import os
import joblib
import pandas as pd
import numpy as np
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

data = joblib.load("model/embedded_data.pkl")
cosine = joblib.load("model/cosine_similarity.pkl")

driver = GraphDatabase.driver(
    os.getenv('NEO4J_URI'),
      auth=(os.getenv('NEO4J_USER'),os.getenv('NEO4J_PASSWORD'))
)

def recommend(movie_title):
    try:
        idx = data[data['title'] == movie_title].index[0]
        similarity = cosine[idx]
        sorted_idx = np.argsort(similarity)[::-1]
        movie = data['title'].iloc[sorted_idx[1:6]].tolist()
        return movie
    except:
        return f"Movie '{movie_title}' not found in database!"

#print(recommend('The Dark Knight'))


def recommend_neo4j(movie_title):
    with driver.session() as session:
        try:
            result = session.run("""
                MATCH (m:Movie {title: $title})<-[:DIRECTED]-(d:Director)-[:DIRECTED]->(other:Movie)
                RETURN other.title
                LIMIT 5
            """, title=movie_title)
            movie = [record["other.title"] for record in result]

            return movie
        except:
            return f"Movie '{movie_title}' not found in database!"
    
#print(recommend_neo4j("The Dark Knight"))


def recommend_by_actor(movie_title):
    with driver.session() as session:
        try:
            result = session.run("""
                MATCH (m:Movie {title: $title})<-[:ACTED_IN]-(a:Actor)-[:ACTED_IN]->(other:Movie)
                RETURN other.title
                LIMIT 5
            """,title=movie_title)
            movie = [record["other.title"] for record in result]

            return movie
        except:
            return f"Movie '{movie_title}' not found in database!"


#print(recommend_by_actor("The Dark Knight"))

def recommend_hybrid(movie_title):
    try:
        tfidf_results = recommend(movie_title)
    except:
        tfidf_results = []

    try:
        director_results = recommend_neo4j(movie_title)
    except:
        director_results = []

    try:
        actor_results = recommend_by_actor(movie_title)
    except:
        actor_results = []

    combined = list(set(tfidf_results + director_results + actor_results))
    combined = [m for m in combined if m != movie_title]

    return combined

