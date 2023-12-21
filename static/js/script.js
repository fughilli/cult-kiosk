$(document).ready(function () {
  const msgerChat = getSelector(".msger-chat");
  const msgerInput = getSelector(".msger-input");
  const msgerForm = getSelector(".msger-inputarea");
  msgerForm.addEventListener("submit", sendMessage);
  const submitButton = document.getElementById("submit-button");
  const submitText = document.getElementById("submit-text");

  console.log("Thread ID:", threadId);
  console.log("Server URL:", serverURL);

  const BOT_NAME = "Blinko";
  const USER_NAME = "Guest User 1";

  // add initial message to prompt the user to interact
  appendMessage({
    role: "assistant",
    created_at: Date.now() / 1000, // appendMessage multiplies created_at by 1000 to get milliseconds
    content: "Hi, it looks like you're trying to join a cult! Maybe I can help you with that... what is your name?",
  });

  // load messages
  var allMessages;
  function getAllMessages(handler) {
    get(`/threads/${threadId}/messages`, (resp) => {
      handler(resp.messages);
    });
  }

  getAllMessages((messages) => {
    console.log("Got All Messages:", messages);
    allMessages = messages;
    appendNewMessages(allMessages);
  });

  // check for active run status every 1 seconds, if there is one
  setInterval(checkActiveRunStatus, 1_000); // ms
  var activeRunID;
  function checkActiveRunStatus() {
    if (!activeRunID) return;

    get(`/threads/${threadId}/runs/${activeRunID}`, (resp) => {
      const run = resp.run;
      if (run.status === "completed") {
        getAllMessages((messages) => {
          // Filter out messages that already exist
          let uniqueNewMessages = messages.filter(
            (newMsg) =>
              !allMessages.some((existingMsg) => existingMsg.id === newMsg.id)
          );
          uniqueNewMessages.sort(sortMessagesAsc);
          appendNewMessages(uniqueNewMessages);
          allMessages.push(...uniqueNewMessages);
        });
        stopCheckingForRunStatus();
      } else if (run.status === "requires_action") {
        console.log("waiting for action");
      } else if (!["queued", "in_progress"].includes(run.status)) {
        stopCheckingForRunStatus();
      }
    });
  }

  function stopCheckingForRunStatus() {
    activeRunID = undefined; // stop checking status for this run
    resetSubmitButton();
  }

  function sendMessage(event) {
    event.preventDefault();

    const msgText = msgerInput.value;
    if (!msgText) return;

    // Disable the button
    updateSubmitButton("Sending...", true);

    post(
      `/threads/${threadId}/messages`,
      { message: msgText },
      (resp) => {
        message = resp.message;
        appendMessage(message);
        allMessages.push(message);
        msgerInput.value = "";

        startNewRun();
      },
      (_xhr, _status, error) => {
        console.error("failed to send message:", error);
        resetSubmitButton();
        removeLastMessage();
      }
    );
  }

  function startNewRun() {
    updateSubmitButton("Thinking...", true);
    post(
      `/threads/${threadId}/runs`,
      {},
      (resp) => {
        const run = resp.run;
        activeRunID = run.id;
      },
      (_xhr, _status, error) => {
        console.error("failed to start a run:", error);
        resetSubmitButton();
      }
    );
  }

  function appendMessage(message) {
    const side = message.role == "user" ? "right" : "left";
    const name = message.role == "user" ? USER_NAME : BOT_NAME;
    const avatarClass = message.role == "user" ? "msg-img-user" : "msg-img-bot";

    // Simple solution for small apps
    const msgHTML = `
    <div class="msg ${side}-msg">
      <div class="msg-img ${avatarClass}"></div>

      <div class="msg-bubble">
        <div class="msg-info">
          <div class="msg-info-name">${name}</div>
          <div class="msg-info-time">${formatDate(
            new Date(message.created_at * 1000)
          )}</div>
        </div>

        <div class="msg-text">${message.content}</div>
      </div>
    </div>
  `;

    msgerChat.insertAdjacentHTML("beforeend", msgHTML);
    msgerChat.scrollTop += 500;
  }

  function appendNewMessages(messages) {
    messages.sort(sortMessagesAsc);
    for (let index = 0; index < messages.length; index++) {
      const message = messages[index];
      appendMessage(message);
    }
  }

  function removeLastMessage() {
    const lastMessage = msgerChat.lastElementChild;

    // Check if the last message is a div and remove it
    if (lastMessage && lastMessage.tagName === "DIV") {
      msgerChat.removeChild(lastMessage);
    }
  }

  // Utils
  function updateSubmitButton(text, disabled = false) {
    submitButton.disabled = disabled;
    submitText.disabled = disabled;
    submitText.placeholder = text;
  }
  function resetSubmitButton() {
    submitButton.disabled = false;
    submitText.disabled = false;
    submitText.placeholder = "Enter your message...";
    //submitButton.innerText = "Send";
  }

  function sortMessagesAsc(msgA, msgB) {
    // sort in ascending order by "created_at"
    return msgA.created_at - msgB.created_at;
  }

  function getSelector(selector, root = document) {
    return root.querySelector(selector);
  }

  function formatDate(date) {
    const formattedDate = new Intl.DateTimeFormat("en-US", {
      hour: "2-digit",
      minute: "2-digit",
    }).format(date);

    return formattedDate;
  }

  function defaultHttpErrorHandler(_xhr, status, error) {
    console.error(`Status: ${status} – Error: ${error}`);
  }

  function get(path, onSuccess, onError, onComplete) {
    sendHttpRequest(
      "GET",
      serverURL + path,
      undefined,
      onSuccess,
      onError,
      onComplete
    );
  }

  function post(path, data, onSuccess, onError, onComplete) {
    sendHttpRequest(
      "POST",
      serverURL + path,
      data,
      onSuccess,
      onError,
      onComplete
    );
  }

  function sendHttpRequest(
    method,
    url,
    data = {},
    onSuccess = undefined,
    onError = defaultHttpErrorHandler,
    onComplete = undefined
  ) {
    $.ajax({
      url,
      type: method,
      contentType: "application/json",
      data: JSON.stringify(data),
      dataType: "json",
      success: onSuccess,
      error: onError,
      complete: onComplete,
    });
  }
});
