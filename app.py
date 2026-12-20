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


def parse_visibilidade(valor, padrao=True):
    if valor is None:
        return padrao
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return bool(valor)
    if isinstance(valor, str):
        normalizado = valor.strip().lower()
        if normalizado in {"true", "1", "sim", "visivel", "visível", "show"}:
            return True
        if normalizado in {"false", "0", "nao", "não", "oculto", "hide"}:
            return False
    return None


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/ramos")
def listar_ramos():
    busca = request.args.get("q", "").strip()
    visivel_param = request.args.get("visivel")
    filtro_visibilidade = parse_visibilidade(visivel_param, padrao=None) if visivel_param is not None else None

    if visivel_param is not None and filtro_visibilidade is None:
        return jsonify({"erro": "Parâmetro 'visivel' inválido. Use true ou false."}), 400

    condicoes = []
    params = []

    if busca:
        condicoes.append("(titulo ILIKE %s OR sobre ILIKE %s)")
        params.extend([f"%{busca}%", f"%{busca}%"])

    if filtro_visibilidade is not None:
        condicoes.append("visibilidade = %s")
        params.append(filtro_visibilidade)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT id, titulo, sobre, visibilidade, criado_em
                FROM ramos
                {where_sql}
                ORDER BY id DESC
                """,
                params,
            )
            rows = cur.fetchall()
    return jsonify(rows)


@app.post("/api/ramos")
def criar_ramo():
    dados = request.get_json(silent=True) or {}
    titulo = (dados.get("titulo") or "").strip()
    sobre = (dados.get("sobre") or "").strip()
    visibilidade = parse_visibilidade(dados.get("visibilidade"), padrao=True)

    if not titulo:
        return jsonify({"erro": "O nome do ramo é obrigatório."}), 400

    if visibilidade is None:
        return jsonify({"erro": "O campo 'visibilidade' deve ser booleano (true/false)."}), 400

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ramos (titulo, sobre, visibilidade)
                VALUES (%s, %s, %s)
                RETURNING id, titulo, sobre, visibilidade, criado_em
                """,
                (titulo, sobre, visibilidade),
            )
            novo = cur.fetchone()
        conn.commit()

    return jsonify(novo), 201


@app.patch("/api/ramos/<int:ramo_id>/visibilidade")
def atualizar_visibilidade(ramo_id: int):
    dados = request.get_json(silent=True) or {}
    visibilidade = parse_visibilidade(dados.get("visibilidade"), padrao=None)

    if visibilidade is None:
        return jsonify({"erro": "Envie 'visibilidade' como true ou false."}), 400

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ramos
                SET visibilidade = %s
                WHERE id = %s
                RETURNING id, titulo, sobre, visibilidade, criado_em
                """,
                (visibilidade, ramo_id),
            )
            atualizado = cur.fetchone()
        conn.commit()

    if not atualizado:
        return jsonify({"erro": "Ramo não encontrado."}), 404

    return jsonify(atualizado)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
