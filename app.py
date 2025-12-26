import pandas as pd
import requests
from datetime import datetime, timedelta
import pytz

import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go

# =========================
# LOGIN USERS
# =========================
VALID_USERS = {
    "admin": "ict123",
    "member": "silverbullet"
}

# =========================
# CONFIG
# =========================
SYMBOL = "BTCUSDT"
WIB = pytz.timezone("Asia/Jakarta")

# =========================
# FETCH BINANCE
# =========================
def fetch_binance_full(symbol, interval, start_dt, end_dt):
    url = "https://api.binance.com/api/v3/klines"
    start_ms = int(start_dt.timestamp() * 1000)
    end_ms = int(end_dt.timestamp() * 1000)
    all_data = []

    while start_ms < end_ms:
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": 1000,
            "startTime": start_ms,
            "endTime": end_ms
        }
        data = requests.get(url, params=params).json()
        if not data:
            break
        all_data += data
        start_ms = data[-1][0] + 1

    df = pd.DataFrame(all_data, columns=[
        "time","open","high","low","close","volume",
        "_","_","_","_","_","_"
    ])
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True).dt.tz_convert(WIB)
    for c in ["open","high","low","close"]:
        df[c] = df[c].astype(float)
    return df

# =========================
# DASH APP
# =========================
app = dash.Dash(__name__)
server = app.server
app.title = "ICT Private Dashboard"

# =========================
# LOGIN PAGE
# =========================
login_layout = html.Div(
    style={"height":"100vh","display":"flex","justifyContent":"center",
           "alignItems":"center","backgroundColor":"#000"},
    children=[
        html.Div(
            style={"width":"320px","padding":"20px","backgroundColor":"#111",
                   "borderRadius":"10px"},
            children=[
                html.H3("ICT Liquidity Login", style={"color":"white","textAlign":"center"}),
                dcc.Input(id="username", placeholder="Username", style={"width":"100%"}),
                dcc.Input(id="password", type="password", placeholder="Password",
                          style={"width":"100%","marginTop":"10px"}),
                html.Button("Login", id="login-btn", n_clicks=0,
                            style={"width":"100%","marginTop":"10px"}),
                html.Div(id="login-msg", style={"color":"red","marginTop":"10px"})
            ]
        )
    ]
)

# =========================
# DASHBOARD
# =========================
dashboard_layout = html.Div(
    style={"backgroundColor":"#000","padding":"10px"},
    children=[
        html.H3("ICT Asia–London–NY Liquidity Model", style={"color":"white"}),
        dcc.DatePickerSingle(
            id="start-date",
            date=(datetime.now(WIB)-timedelta(days=1)).date()
        ),
        dcc.DatePickerSingle(
            id="end-date",
            date=datetime.now(WIB).date()
        ),
        dcc.Dropdown(
            id="time-frame",
            options=[
                {"label":"1m","value":"1m"},
                {"label":"5m","value":"5m"},
                {"label":"15m","value":"15m"},
                {"label":"1h","value":"1h"},
            ],
            value="5m",
            style={"width":"150px"}
        ),
        dcc.Graph(id="chart", style={"height":"85vh"})
    ]
)

# =========================
# ROOT
# =========================
app.layout = html.Div([
    dcc.Store(id="login-state", storage_type="session"),
    html.Div(id="page-content")
])

# =========================
# LOGIN CALLBACK
# =========================
@app.callback(
    Output("login-state","data"),
    Output("login-msg","children"),
    Input("login-btn","n_clicks"),
    State("username","value"),
    State("password","value"),
    prevent_initial_call=True
)
def do_login(n, user, pwd):
    if user in VALID_USERS and VALID_USERS[user] == pwd:
        return {"logged":True}, ""
    return dash.no_update, "Invalid login"

# =========================
# ROUTING
# =========================
@app.callback(
    Output("page-content","children"),
    Input("login-state","data")
)
def route(data):
    if data and data.get("logged"):
        return dashboard_layout
    return login_layout

# =========================
# CHART
# =========================
@app.callback(
    Output("chart","figure"),
    Input("start-date","date"),
    Input("end-date","date"),
    Input("time-frame","value")
)
def update_chart(start_date, end_date, tf):
    start_dt = WIB.localize(datetime.combine(pd.to_datetime(start_date), datetime.min.time()))
    end_dt = WIB.localize(datetime.combine(pd.to_datetime(end_date), datetime.max.time()))
    df = fetch_binance_full(SYMBOL, tf, start_dt, end_dt)

    fig = go.Figure()
    fig.add_candlestick(
        x=df["time"], open=df["open"], high=df["high"],
        low=df["low"], close=df["close"]
    )
    fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False)
    return fig

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=False)
