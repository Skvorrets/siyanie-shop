// АИС «Сияние» — проверка форм в браузере (вторая проверка всегда делается на сервере)

// Надёжный пароль: не меньше 8 символов, строчная, заглавная буква и цифра
function isStrong(p) {
  return p.length >= 8 && /[a-zа-я]/.test(p) && /[A-ZА-Я]/.test(p) && /\d/.test(p);
}

document.querySelectorAll("form.js-validate").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    var messages = [];
    form.querySelectorAll("input, select").forEach(function (field) {
      field.classList.remove("invalid");
      var label = field.parentElement.textContent.trim().split("\n")[0];
      if (!field.checkValidity()) {
        field.classList.add("invalid");
        messages.push("Проверьте поле «" + label + "»");
      }
      if (field.dataset.strong && field.value !== "" && !isStrong(field.value)) {
        field.classList.add("invalid");
        messages.push("Пароль: не меньше 8 символов, заглавные и строчные буквы, цифра");
      }
    });
    var box = form.querySelector(".form-error");
    if (messages.length > 0) {
      event.preventDefault();
      if (box) { box.textContent = messages.join(". ") + "."; }
    }
  });
});

// Подтверждение перед удалением и отменой
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});
