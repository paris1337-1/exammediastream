from flask import Flask, render_template, request
import pandas as pd
import pymysql
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db = pymysql.connect(
    host="localhost",
    user="root",
    password="1337",
    database="media_streaming"
)

cursor = db.cursor()

@app.route("/", methods=["GET", "POST"])
def index():

    data = None
    message = ""

    if request.method == "POST":

        file = request.files["file"]

        if file:

            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            df = pd.read_csv(filepath)

            df = df[df["playbackDurationSec"] >= 10]
            df["deviceType"] = df["deviceType"].fillna("unknown")

            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

            now = pd.Timestamp.now()
            df = df[df["timestamp"] <= now]

            for _, row in df.iterrows():
                cursor.execute("""
                INSERT INTO StreamLogs
                (userId, trackId, artistName, trackTitle, timestamp, playbackDurationSec, deviceType)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                """, (
                    int(row["userId"]),
                    int(row["trackId"]),
                    row["artistName"],
                    row["trackTitle"],
                    row["timestamp"],
                    int(row["playbackDurationSec"]),
                    row["deviceType"]
                ))

            db.commit()

            data = df.to_html(classes="table table-striped", index=False)
            message = "Деректер базаға сақталды"

    return render_template("index.html", data=data, message=message)


@app.route("/analytics")
def analytics():

    # TOP tracks
    cursor.execute("""
    SELECT trackTitle, COUNT(*) as total
    FROM StreamLogs
    GROUP BY trackTitle
    ORDER BY total DESC
    LIMIT 10
    """)
    top_tracks = cursor.fetchall()

    # devices
    cursor.execute("""
    SELECT deviceType, COUNT(*) as total
    FROM StreamLogs
    GROUP BY deviceType
    """)
    devices = cursor.fetchall()

    # hourly activity
    cursor.execute("""
    SELECT HOUR(timestamp) as hour, COUNT(*) as total
    FROM StreamLogs
    GROUP BY hour
    ORDER BY hour
    """)
    hours = cursor.fetchall()

    return render_template(
        "analytics.html",
        top_tracks=top_tracks,
        devices=devices,
        hours=hours
    )


if __name__ == "__main__":
    app.run(debug=True)