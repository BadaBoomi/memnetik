document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".memetik-chat").forEach((root) => {
    const form = root.querySelector(".memetik-chat__form");
    const input = form.querySelector("textarea");
    const messages = root.querySelector(".memetik-chat__messages");
    const status = root.querySelector(".memetik-chat__status");
    const button = form.querySelector("button");
    const history = [];
    const sessionId = crypto.randomUUID();

    function addMessage(role, text) {
      const item = document.createElement("article");
      item.className = `memetik-chat__message memetik-chat__message--${role}`;
      const label = document.createElement("strong");
      label.textContent = role === "user" ? "Du" : "Ada";
      const content = document.createElement("p");
      content.textContent = text;
      item.append(label, content);
      messages.append(item);
      item.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const message = input.value.trim();
      if (!message || button.disabled) return;

      button.disabled = true;
      input.disabled = true;
      status.textContent = window.MemetikChat.labels.sending;
      addMessage("user", message);

      const body = new URLSearchParams({
        action: "memetik_chat_send",
        nonce: window.MemetikChat.nonce,
        message,
        history: JSON.stringify(history.slice(-20)),
        session_id: sessionId,
      });

      try {
        const response = await fetch(window.MemetikChat.ajaxUrl, {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
          body,
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
          throw new Error(data.data?.message || window.MemetikChat.labels.error);
        }

        const answer = data.data.answer;
        addMessage("assistant", answer);
        history.push(
          { role: "user", content: message },
          { role: "assistant", content: answer },
        );
        history.splice(0, Math.max(0, history.length - 20));
        input.value = "";
        status.textContent = "";
      } catch (error) {
        status.textContent = error.message || window.MemetikChat.labels.error;
      } finally {
        button.disabled = false;
        input.disabled = false;
        input.focus();
      }
    });
  });
});
