document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("memetik-chat-test");
  const result = document.getElementById("memetik-chat-test-result");
  if (!button || !result || !window.MemetikChatAdmin) return;

  button.addEventListener("click", async () => {
    button.disabled = true;
    result.textContent = window.MemetikChatAdmin.checking;
    result.className = "";

    const body = new URLSearchParams({
      action: "memetik_chat_test_endpoint",
      nonce: window.MemetikChatAdmin.nonce,
    });

    try {
      const response = await fetch(window.MemetikChatAdmin.ajaxUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
        body,
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.data?.message || window.MemetikChatAdmin.failure);
      }
      result.textContent = window.MemetikChatAdmin.success;
      result.className = "memetik-chat-admin-success";
    } catch (error) {
      result.textContent = error.message || window.MemetikChatAdmin.failure;
      result.className = "memetik-chat-admin-error";
    } finally {
      button.disabled = false;
    }
  });
});
