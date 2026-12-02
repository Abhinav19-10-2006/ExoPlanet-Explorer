from flask import Flask, jsonify, request, render_template, redirect, url_for
import pandas as pd
import numpy as np
from flask_cors import CORS
import os
import plotly.graph_objs as go
import plotly.io as pio
app = Flask(__name__)
CORS(app) 
csv_units = r"/Users/abhinavkeshav/Desktop/sadasd/habitable.csv"
csv_hwo = r"/Users/abhinavkeshav/Desktop/sadasd/hwo_filtered_exoplanets.csv"
if not os.path.exists(csv_units):
    raise FileNotFoundError(f"CSV file not found: {csv_units}")
if not os.path.exists(csv_hwo):
    raise FileNotFoundError(f"CSV file not found: {csv_hwo}")
df_units = pd.read_csv(csv_units)
df_hwo = pd.read_csv(csv_hwo)
df_units.replace('', np.nan, inplace=True)
df_hwo.replace('', np.nan, inplace=True)

def get_df(source):
    return df_hwo if source.lower() == "hwo" else df_units
@app.route('/', methods=['GET'])
def login_page():
    return render_template('login.html')

# Login Form Submission
@app.route('/login', methods=['POST'])
def login():
    nasa_id = request.form.get('nasa-id')
    password = request.form.get('password')

    # Simple auth check (replace with real authentication if needed)
    if nasa_id == "admin" and password == "1234":
        return redirect(url_for('main_page'))
    else:
        return render_template('login.html', error="Invalid credentials")

# Main page (index)
@app.route('/main', methods=['GET'])
def main_page():
    return render_template('index.html')

# Visual page
@app.route('/visual', methods=['GET'])
def visual_page():
    return render_template('visual.html')

# Health check
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "API running"}), 200

# Get planets list
@app.route('/planets', methods=['GET'])
def get_planets():
    source = request.args.get('source', default='units').lower()
    df = get_df(source)

    # Required columns check
    required_columns = [
        'Habitability Score', 'Distance (light years)', 'Rating (out of 5)', 'Planet Name'
    ]
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        return jsonify({'error': f'Missing columns: {missing_cols}', 'available_columns': list(df.columns)}), 500

    min_score = request.args.get('min_score', type=float)
    max_distance = request.args.get('max_distance', type=float)
    min_rating = request.args.get('min_rating', type=float)
    sort_by = request.args.get('sort_by', default='Habitability Score')
    sort_order = request.args.get('sort_order', default='desc')
    search = request.args.get('search', default='')

    filtered_df = df.copy()
    try:
        if min_score is not None:
            filtered_df = filtered_df[filtered_df['Habitability Score'] >= min_score]
        if max_distance is not None:
            filtered_df = filtered_df[filtered_df['Distance (light years)'] <= max_distance]
        if min_rating is not None:
            filtered_df = filtered_df[filtered_df['Rating (out of 5)'] >= min_rating]
        if search:
            filtered_df = filtered_df[filtered_df['Planet Name'].str.contains(search, case=False, na=False)]
        if sort_by not in filtered_df.columns:
            sort_by = 'Habitability Score'
        ascending = sort_order.lower() == 'asc'
        filtered_df = filtered_df.sort_values(by=sort_by, ascending=ascending)
    except Exception as e:
        return jsonify({'error': f'Filtering/sorting error: {str(e)}'}), 500

    result = filtered_df.to_dict('records')
    for item in result:
        for key, value in item.items():
            if pd.isna(value):
                item[key] = None
    return jsonify(result)

# Get single planet by name
@app.route('/planets/<planet_name>', methods=['GET'])
def get_planet(planet_name):
    source = request.args.get('source', default='units').lower()
    df = get_df(source)

    if 'Planet Name' not in df.columns:
        return jsonify({'error': 'Missing column: Planet Name', 'available_columns': list(df.columns)}), 500

    planet_data = df[df['Planet Name'].str.lower() == planet_name.lower()]

    if planet_data.empty:
        return jsonify({'error': 'Planet not found'}), 404

    result = planet_data.to_dict('records')
    for item in result:
        for key, value in item.items():
            if pd.isna(value):
                item[key] = None
    return jsonify(result)

# Get statistics
@app.route('/stats', methods=['GET'])
def get_stats():
    source = request.args.get('source', default='units').lower()
    df = get_df(source)

    try:
        stats = {
            'total_planets': len(df),
            'average_habitability': df['Habitability Score'].mean(),
            'max_habitability': df['Habitability Score'].max(),
            'min_habitability': df['Habitability Score'].min(),
            'average_distance': df['Distance (light years)'].mean(),
            'rating_distribution': df['Rating (out of 5)'].value_counts().to_dict()
        }
    except Exception as e:
        return jsonify({'error': f'Stats error: {str(e)}', 'available_columns': list(df.columns)}), 500

    for key, value in stats.items():
        if pd.isna(value):
            stats[key] = None

    return jsonify(stats)
@app.route('/visualize', methods=['GET'])
def visualize():
    source = request.args.get('source', default='units').lower()
    df = get_df(source)

    if 'Rating (out of 5)' not in df.columns:
        return jsonify({'error': 'Missing column: Rating (out of 5)', 'available_columns': list(df.columns)}), 500

    rating_counts = df['Rating (out of 5)'].value_counts().sort_index()
    fig = go.Figure(
        data=[go.Bar(x=rating_counts.index.astype(str), y=rating_counts.values)],
        layout=go.Layout(
            title='Number of Planets per Rating',
            xaxis=dict(title='Rating (out of 5)'),
            yaxis=dict(
                title='Number of Planets',
                dtick=1,  # Set tick interval to 1
                range=[0, max(rating_counts.values) + 1]  # Set y-axis range from 0 to max count + 1
            )
        )
    )
    
    # Add text labels on top of each bar
    fig.update_traces(
        text=rating_counts.values,
        textposition='outside',
        texttemplate='%{text}'
    )
    
    return jsonify(pio.to_json(fig))
if __name__ == '__main__':
    app.run(debug=True, port=5000)