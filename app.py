import os
from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("A variável DATABASE_URL não foi encontrada no .env")

app = Flask(__name__, static_folder="static", static_url_path="")


def get_conn():
    # Neon exige SSL; se a connection string já tiver sslmode=require, o psycopg respeita
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/ramos")
def listar_ramos():
    busca = request.args.get("q", "").strip()
    with get_conn() as conn:
        with conn.cursor() as cur:
            if busca:
                cur.execute(
                    """
                    SELECT id, titulo, sobre, criado_em
                    FROM ramos
                    WHERE titulo ILIKE %s OR sobre ILIKE %s
                    ORDER BY id DESC
                    """,
                    (f"%{busca}%", f"%{busca}%"),
                )
            else:
                cur.execute(
                    "SELECT id, titulo, sobre, criado_em FROM ramos ORDER BY id DESC"
                )
            rows = cur.fetchall()
    return jsonify(rows)


@app.post("/api/ramos")
def criar_ramo():
    dados = request.get_json(silent=True) or {}
    titulo = (dados.get("titulo") or "").strip()
    sobre = (dados.get("sobre") or "").strip()

    if not titulo:
        return jsonify({"erro": "O nome do ramo é obrigatório."}), 400

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ramos (titulo, sobre)
                VALUES (%s, %s)
                RETURNING id, titulo, sobre, criado_em
                """,
                (titulo, sobre),
            )
            novo = cur.fetchone()
        conn.commit()

    return jsonify(novo), 201


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")