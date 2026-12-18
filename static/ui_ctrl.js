const mainTitle = document.getElementById("ramos_title");
const container = document.getElementById("container");
const searchInput = document.getElementById("search");
const titleInput = document.getElementById("title");
const aboutInput = document.getElementById("about");

mainTitle.style.display = "none";

function renderRamo(ramo) {
    const card = document.createElement("div");
    card.className = "notes";
    card.dataset.titulo = (ramo.titulo || "").toLowerCase();

    const h2 = document.createElement("h2");
    h2.className = "note_text";
    h2.textContent = ramo.titulo;

    const p = document.createElement("p");
    p.className = "note_text";
    p.textContent = ramo.sobre;

    card.appendChild(h2);
    card.appendChild(p);
    container.appendChild(card);

    showup(card); // <-- adicione esta linha
}

function atualizarVisibilidadeTitulo() {
    const totalCards = container.querySelectorAll(".notes").length;
    mainTitle.style.display = totalCards > 0 ? "block" : "none";
}

async function carregarRamos() {
    const resp = await fetch("/api/ramos");
    if (!resp.ok) return;

    const ramos = await resp.json();
    container.querySelectorAll(".notes").forEach((el) => el.remove());
    ramos.forEach(renderRamo);
    atualizarVisibilidadeTitulo();
    filter_notes();
}

async function create_ui() {
    const title = titleInput.value.trim();
    const about = aboutInput.value.trim();

    if (!title) return;

    const resp = await fetch("/api/ramos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titulo: title, sobre: about }),
    });

    if (!resp.ok) {
        console.error("Erro ao salvar ramo no Neon");
        return;
    }

    const criado = await resp.json();
    renderRamo(criado);
    atualizarVisibilidadeTitulo();

    titleInput.value = "";
    aboutInput.value = "";
    filter_notes();
}

function filter_notes() {
    const query = searchInput.value.toLowerCase();
    const notes = container.querySelectorAll(".notes");

    notes.forEach((note) => {
        const titulo = note.dataset.titulo || "";
        const matches = titulo.includes(query);
        note.style.display = matches ? "" : "none";
    });
}

document.addEventListener("DOMContentLoaded", carregarRamos);
