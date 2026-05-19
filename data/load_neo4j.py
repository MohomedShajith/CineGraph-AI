import os
import sys
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'model'))
from neo4j import GraphDatabase
from dotenv import load_dotenv
from utils import extract_names

load_dotenv()


driver = GraphDatabase.driver(
    os.getenv('NEO4J_URI'),
      auth=(os.getenv('NEO4J_USER'),os.getenv('NEO4J_PASSWORD'))
)

driver.verify_connectivity()
print("Connected to Neo4j!")

base = os.path.dirname(os.path.abspath(__file__))
movies = pd.read_csv(os.path.join(base, '..', 'data', 'tmdb_5000_movies.csv'))
credits = pd.read_csv(os.path.join(base, '..', 'data', 'tmdb_5000_credits.csv'))

data = pd.merge(movies, credits, left_on='id', right_on='movie_id')

drop_cols = ['budget', 'homepage', 'original_language', 'original_title', 
             'production_companies', 'production_countries', 'release_date', 
             'revenue', 'runtime', 'spoken_languages', 'status', 'tagline', 
             'vote_count', 'movie_id', 'title_y']

data = data.drop(columns=drop_cols)
data = data.rename(columns={'title_x': 'title'})
data = data.dropna(subset=['overview'])

data['genres'] = data['genres'].apply(extract_names)
data['keywords'] = data['keywords'].apply(extract_names)
data['cast'] = data['cast'].apply(extract_names)
data['crew'] = data['crew'].apply(lambda x: extract_names(x, job='Director'))
data['cast'] = data['cast'].apply(lambda x: x[:3])

def create_movie(tx, movie_id, title, popularity, vote_average):
    tx.run("""
        MERGE (m:Movie {id: $id})
        SET m.title = $title,
            m.popularity = $popularity,
            m.vote_average = $vote_average
    """, id=movie_id, title=title, popularity=popularity, vote_average=vote_average)

def create_actor(tx, name):
    tx.run("""
        MERGE (a:Actor{name:$name})
""",name=name
 )
    
def create_director(tx, name):
    tx.run("""
        MERGE (d:Director{name:$name})
""",name=name
 )
    
def create_genre(tx, name):
    tx.run("""
        MERGE (g:Genre{name:$name})
""",name=name
 )

def create_acted_in(tx, actor_name, movie_id):
    tx.run("""
        MATCH (a:Actor {name: $actor_name})
        MATCH (m:Movie {id: $movie_id})
        MERGE (a)-[:ACTED_IN]->(m)
    """, actor_name=actor_name, movie_id=movie_id)

def create_directed(tx, director_name, movie_id):
    tx.run("""
        MATCH (d:Director {name: $director_name})
        MATCH (m:Movie {id: $movie_id})
        MERGE (d)-[:DIRECTED]->(m)
    """, director_name=director_name, movie_id=movie_id)

def create_in_genre(tx, genre_name, movie_id):
    tx.run("""
        MATCH (g:Genre {name: $genre_name})
        MATCH (m:Movie {id: $movie_id})
        MERGE (m)-[:IN_GENRE]->(g)
    """, genre_name=genre_name, movie_id=movie_id)


print("Loading data into Neo4j...")

with driver.session() as session:
    for _, row in data.iterrows():
        session.execute_write(create_movie, row['id'], row['title'], row['popularity'], row['vote_average'])

        for actor in row['cast']:
            session.execute_write(create_actor, actor)
            session.execute_write(create_acted_in, actor, row['id'])

        for director in row['crew']:
            session.execute_write(create_director, director)
            session.execute_write(create_directed, director, row['id'])

        for genre in row['genres']:
            session.execute_write(create_genre, genre)
            session.execute_write(create_in_genre, genre, row['id'])

print("Done! All nodes and relationships created.")
driver.close()
        