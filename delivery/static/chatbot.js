(function () {
    const widget = document.getElementById("chatbot-widget");
    if (!widget) return;
    const windowEl = document.getElementById("chatbot-window");
    const toggle = document.getElementById("chatbot-toggle");
    const close = document.getElementById("chatbot-close");
    const form = document.getElementById("chatbot-form");
    const input = document.getElementById("chatbot-input");
    const messages = document.getElementById("chatbot-messages");

    function setOpen(open) {
        windowEl.hidden = !open;
        toggle.setAttribute("aria-expanded", String(open));
        if (open) input.focus();
    }
    toggle.addEventListener("click", () => setOpen(windowEl.hidden));
    close.addEventListener("click", () => setOpen(false));

    function addMessage(text, who) {
        const node = document.createElement("div");
        node.className = "chatbot-message " + who;
        node.textContent = text;
        messages.appendChild(node);
        messages.scrollTop = messages.scrollHeight;
        return node;
    }

    function addJobResults(jobs) {
        if (!jobs || !jobs.length) return;
        const container = document.createElement("div");
        container.className = "chatbot-job-results";
        jobs.forEach(job => {
            const card = document.createElement("div");
            card.className = "chatbot-job-card";
            const fields = [
                ["Title", job.title],
                ["Company", job.company],
                ["Location", job.location],
                ["Skills", job.skills],
                ["Experience", job.experience],
                ["Salary", job.salary],
                ["Employment", job.employment_type],
                ["Deadline", job.deadline],
            ];
            fields.forEach(([label, value]) => {
                if (value) {
                    const row = document.createElement("div");
                    row.innerHTML = "<strong></strong> ";
                    row.querySelector("strong").textContent = label + ":";
                    row.append(document.createTextNode(" " + value));
                    card.appendChild(row);
                }
            });
            if (job.apply_link) {
                const link = document.createElement("a");
                link.href = job.apply_link;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                link.textContent = "Apply link";
                card.appendChild(link);
            }
            container.appendChild(card);
        });
        messages.appendChild(container);
        messages.scrollTop = messages.scrollHeight;
    }

    async function sendMessage(text) {
        text = text.trim();
        if (!text) return;
        addMessage(text, "user");
        const loading = addMessage("Thinking...", "bot loading");
        const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
        const body = new FormData();
        body.append("message", text);
        try {
            const response = await fetch(widget.dataset.endpoint, {
                method: "POST",
                headers: {"X-CSRFToken": csrf, "Accept": "application/json"},
                body
            });
            const data = await response.json();
            loading.remove();
            addMessage(data.reply || data.error || "The assistant could not respond.", "bot");
            addJobResults(data.jobs);
        } catch (error) {
            loading.remove();
            addMessage("The assistant is unavailable. Please try again.", "bot");
        }
        input.value = "";
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        sendMessage(input.value);
    });
    document.querySelectorAll(".chatbot-suggestions button").forEach(button => {
        button.addEventListener("click", () => sendMessage(button.dataset.message));
    });
})();
