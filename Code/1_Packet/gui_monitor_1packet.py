import pandas as pd
from dash import Dash, dcc, html
from dash.dependencies import Input, Output

app = Dash(__name__)

app.layout = html.Div([
    html.H3("Latency Monitoring"),
    
    html.Div([
        html.H4("Biểu đồ Latency"),
        dcc.Graph(id='latency-graph'),
    ]),
    
    html.Div([
        html.H4("Tổng latency 5 mẫu gần nhất"),
        dcc.Graph(id='sum-graph'),
    ]),

    dcc.Interval(id='interval', interval=5000, n_intervals=0)
])

@app.callback(
    [Output('latency-graph', 'figure'),
     Output('sum-graph', 'figure')],
    Input('interval', 'n_intervals')
)
def update_graph(n):
    # Đọc dữ liệu từ file CSV
    df = pd.read_csv('/home/hoangle/csvfile/monitor.csv')
    df = df.tail(30)
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    
    # Tính tổng 5 mẫu gần nhất
    df['Latency_sum5'] = df['Latency'].rolling(window=5).sum()

    # Biểu đồ latency gốc
    fig_latency = {
        'data': [
            {
                'x': df['Timestamp'],
                'y': df['Latency'],
                'type': 'line',
                'name': 'Latency (ms)',
                'line': {'color': 'green'}
            }
        ],
    }

    # Biểu đồ tổng 5 mẫu gần nhất
    if not df['Latency_sum5'].isnull().all():
        last_sum = df['Latency_sum5'].iloc[-1]
        # mau xanh binh thuong, lon hon nguong phat hien bat thuong doi mau do
        sum_color = 'blue' if last_sum <= 11 else 'red' 
    else:
        sum_color = 'gray'

    fig_sum = {
        'data': [
            {
                'x': df['Timestamp'],
                'y': df['Latency_sum5'],
                'type': 'line',
                'name': 'Sum 5 newest samples',
                'line': {'color': sum_color, 'dash': 'solid'}
            }
        ],
    }

    return fig_latency, fig_sum

if __name__ == '__main__':
    app.run(debug=True)

