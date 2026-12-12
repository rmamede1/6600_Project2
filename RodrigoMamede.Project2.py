import streamlit as st
import pandas as pd
import boto3
import ast #turns text like "['fire', 'flying']" into a real list


st.set_page_config(page_title="IE 6600 - Project 2", layout="wide")
st.title("A Deployed Streamlit App — AWS S3 + PaaS Hosting")
st.write(
    "This minimal app demonstrates the exact pattern Project 2 needs: read from S3, "
    "cache it, visualize it, and deploy it -- with credentials coming from environment "
    "variables, not a hardcoded key."
)

BUCKET_NAME = "ie6600-mamede2-2026"  # <-- replace with your own S3 bucket from Session 6
FILE_KEY = "assignment3_pipeline_output.csv"


@st.cache_data
def load_data():
    # boto3 automatically picks up AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_DEFAULT_REGION
    # from environment variables -- no credentials appear anywhere in this code.
    s3 = boto3.client("s3")
    response = s3.get_object(Bucket=BUCKET_NAME, Key=FILE_KEY)
    return pd.read_csv(response["Body"])


df = load_data()

# Convert list columns from text to real list
df["types"] = df["types"].apply(ast.literal_eval) # for secondary main/types
df["moves"] = df["moves"].apply(ast.literal_eval) # neede for count moves

# Extra columns in df keeping one row per Pokemon
df["number_moves"] = df["moves"].str.len() # count moves
df["height_m"] = df["height"] / 10 # convert decimeters to meters
df["weight_kg"] = df["weight"] / 10 # convert hectograms to kilograms
df["main_type"] = df["types"].str[0] # first type is the main type
df["secondary_type"] = df["types"].str[1].fillna("None") # second type is the secondary type, if it exists

# Table with one row per Pokemon + move
df_moves = df[["name", "moves"]].explode("moves")

# Quick check
print(df[["name", "number_moves", "height_m", "weight_kg", "main_type", "secondary_type"]])
print(df_moves.shape)
print(df_moves)

# Filter 1 - Create the filters for Pokemon
pokemon = st.sidebar.multiselect(
    "Choose a Pokemon", 
    options = sorted(df["name"].unique()), # alphabetical list of names
    default = sorted(df["name"].unique()), # start will all Pokemons selected
)

# Filter 2 - Create the filters for main_type
pokemon = st.sidebar.multiselect(
    "Choose a type", 
    options = sorted(df["main_type"].unique()), # alphabetical list of names
    default = sorted(df["main_type"].unique()), # start will all Pokemons selected
)


# Apply both filter to df
filtered = df[df["name"].isin(pokemon) & df["main_type"].isin(pokemon)]

# Apply both filter to df_moves
filtered_moves = df_moves[df_moves["name"].isin(filtered["name"])]