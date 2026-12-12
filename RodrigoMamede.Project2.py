import streamlit as st
import pandas as pd
import boto3
import ast #turns text like "['fire', 'flying']" into a real list


st.set_page_config(page_title="IE 6600 - Project 2", layout="wide")
st.title("Pokemon App")
st.write(
    "This app shows the characteristics of five selected Pokemon. This app uses the csv created on Assignment 3 and uploaded on AWS S3. "
    "Using the filters, you can explore the information displayed here, you will be able to understand the number of moves, comparison between height vs weight vs number of moves, types and download all the information. "
    "The main takeaway is that although Pokemon are different in several factors like type, height and weight, they do not have the same amount of moves, and for this specific sample, heavier Pokemon learned more moves."

)

##### DATA SECTION #####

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

# Capitalize the name of the Pokemon
df["name"] = df["name"].str.title()

# Extra columns in df keeping one row per Pokemon
df["number_moves"] = df["moves"].str.len() # count moves
df["height_m"] = df["height"] / 10 # convert decimeters to meters
df["weight_kg"] = df["weight"] / 10 # convert hectograms to kilograms
df["main_type"] = df["types"].str[0] # first type is the main type
df["secondary_type"] = df["types"].str[1].fillna("None") # second type is the secondary type, if it exists


# Table with one row per Pokemon + move
df_moves = df[["name", "moves"]].explode("moves")


##### FILTER SECTION #####

# Filter 1 - Create the filters for Pokemon
pokemon = st.sidebar.multiselect(
    "Choose a Pokemon", 
    options = sorted(df["name"].unique()), # alphabetical list of names
    default = sorted(df["name"].unique()), # start will all Pokemon selected
)

# Recommend the user to select at least one Pokemon
if len(pokemon) == 0:
    # Message to the user select at least one Pokemon
    st.sidebar.warning("Select at least one Pokemon.")
    # Nothing runs if there is no Pokemon selected
    st.stop () 

# Filter 2 - Create the filters for main_type
# Get the main types only for selected Pokemon
available_types = sorted(df[df["name"].isin(pokemon)]["main_type"].unique())

types = st.sidebar.multiselect(
    "Choose the type", 
    options = available_types, # alphabetical list of names
    default = available_types, # start will all Pokemon selected
)


# Apply both filter to df
filtered = df[df["name"].isin(pokemon) & df["main_type"].isin(types)]

# Apply both filter to df_moves
filtered_moves = df_moves[df_moves["name"].isin(filtered["name"])]


##### IMAGES SECTION #####
# Images just to illustrate the Pokemon selected, no interaction
st.sidebar.markdown("---") # Horizontal line to separate the filters
st.sidebar.subheader("Pokemon in this study") # Title above the Pokemon

# PokeAPI ID of each Pokemon
pokemon_ids = {
    "Charizard": 6,
    "Blastoise": 9,
    "Articuno": 144,
    "Moltres": 146,
    "Wobbuffet": 202,
}

# Official base of Pokemon, this GitHub also belongs to PokeAPI that I used on my assignment 3
base_url = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/"

# Build one image and caption per Pokemon
image_urls = [base_url + str(pid) + ".png" for pid in pokemon_ids.values()]

# Look up the types of each Pokémon in df (full data, not filtered, so all 5 always show)
types_by_name = df.set_index("name")["types"]   # name → list of types, e.g. "Charizard" → ["fire", "flying"]

# Caption = name + types, e.g. "Charizard: Fire / Flying"
captions = [
    name + ": " + " / ".join(t.title() for t in types_by_name[name])   # join the types with " / ", capitalized
    for name in pokemon_ids.keys()                                      # same order as the images
]

# show all images side by side or new lines if necessary
st.sidebar.image(image_urls, caption = captions, width = 90)

st.sidebar.caption("Images and data: PokeAPI")


##### CHART SECTION #####
# The dashboard will have two rows, first will have two charts and the second will have one chart and one table of contents

# Chart 1 - Number of moves per Pokemon
# If there is no Pokemon selected, the chart will stop here
if filtered.empty:
    # Show the message to the user select one Pokemon
    st.warning("Select at least one type of Pokemon.")
    # Stop the chart
    st.stop()

# Row 1: Two columns side by side
col1, col2 = st.columns(2) # each one is one chart

with col1: # everything inside col1 will be addressed to col1
    st.subheader("Number of moves per Pokemon") # Title of the chart

    # Select the two columns the chart needs and give better names for the users
    chart1_data = filtered[["name", "number_moves"]].rename(
        columns = {
            "name": "Pokemon", 
            "number_moves": "Number of moves"
            }
    )
    # Create the horizontal bar chart
    st.bar_chart(
        chart1_data,                
        x = "Pokemon",              #categories become the name of the Pokemon
        y = "Number of moves",      # values
        horizontal = True,          # True to make the chart horizontal
        sort = "-Number of moves"   # signal "-" create descending order
    )


# Chart 2 - Height vs weight
with col2: # same rule of chart 1
    st.subheader("Height vs weight") #Title of the chart

    #Select the columns this chart need and change the names for the user
    chart2_data = filtered[["name", "height_m", "weight_kg", "number_moves"]].rename(
        columns = {
            "name": "Pokemon",
            "height_m": "Height (m)",
            "weight_kg": "Weight (kg)",
            "number_moves": "Number of moves"
        }
    )

    # Bubble chart with each Pokemon being one buble and the bubble size showing the number of moves
    st.scatter_chart(
        chart2_data,
        x = "Weight (kg)",
        y = "Height (m)",
        size = "Number of moves",  # Bigger bubbles = more moves
        color = "Pokemon", # one colour per Pokemon
    )


# Chart 3 - Pokemon by maint type
col3, col4 = st.columns(2) # Second row of the app

with col3: # Same rule, everything indented here will reflect to this chart
    st.subheader("Pokemon by main type")  # Chart title

    # Filter the columns needed and changing the name for better user experience
    chart3_data = (
        filtered.groupby(["main_type", "secondary_type"]) # one group per combination of type
        .size()                                            # number of Pokemon in each group
        .reset_index(name = "Number of Pokemon")        # Turn the result back into a table with a count column
        .rename(
            columns = {
                "main_type": "Main type",
                "secondary_type": "Secondary type"
            })
    )

    # Crete the bar chart
    st.bar_chart(
        chart3_data,
        x = "Main type",
        y = "Number of Pokemon",
        color = "Secondary type", # Pokemon with a secondary type will have a different colour
    )

# Table of contents
with col4: # Same rule of the chart 4
    st.subheader ("Pokemon data") # Title of the chart

    #Build the table from the filtered data, so it matches the charts
    table = filtered_moves.merge(
        filtered[["name", "main_type", "secondary_type", "height_m", "weight_kg"]],
        on = "name",
    )

    # Readable columns name for the users
    table = table.rename(
        columns = {
            "name": "Pokemon",
            "main_type": "Main type",
            "secondary_type": "Secondary type",
            "height_m": "Height (m)",
            "weight_kg": "Weight (kg)",
            "moves": "Move",
        }
    )
    
    # Set the order of the table
    table = table[["Pokemon", "Main type", "Secondary type", "Height (m)", "Weight (kg)", "Move"]]

    # Show the table
    st.dataframe(table, hide_index = True)

# AI Disclosure: This Project used AI assistance (Claude Opus 5.5) in accordance with Northeastern University's Policy. 
# I also assure that this project was made by myself where I am the responsible for the result and explain the solution when requested.
