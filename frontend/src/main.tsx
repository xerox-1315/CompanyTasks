import { useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";

import "./styles.css";

function Register() {
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<{ text: string; success: boolean } | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    setPending(true);
    setNotice(null);

    try {
      const response = await fetch("/api/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ login: fields.get("login"), password: fields.get("password") }),
      });
      const result = await response.json();

      if (!response.ok) {
        const text = typeof result.detail === "string" ? result.detail : "Регистрация не удалась.";
        setNotice({ text, success: false });
        return;
      }

      form.reset();
      setNotice({ text: result.message, success: true });
    } catch {
      setNotice({ text: "Не удалось связаться с сервером. Попробуйте ещё раз.", success: false });
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="card">
      <h1>Регистрация</h1>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="login">Логин</label>
          <input
            id="login"
            name="login"
            autoComplete="username"
            minLength={3}
            maxLength={32}
            aria-describedby="login-hint"
            required
          />
          <small id="login-hint">3–32 символа. Латинские буквы, цифры и символы . _ -</small>
        </div>
        <div className="field">
          <label htmlFor="password">Пароль</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            aria-describedby="password-hint"
            required
          />
          <small id="password-hint">
            От 8 символов, включая заглавную и строчную буквы, цифру и специальный символ.
          </small>
        </div>
        <button type="submit" disabled={pending}>
          {pending ? "Создаём учётную запись…" : "Зарегистрироваться"}
        </button>
      </form>
      <div aria-live="polite">
        {notice && <p className={notice.success ? "notice success" : "notice error"}>{notice.text}</p>}
      </div>
    </section>
  );
}

function App() {
  const isRegister = window.location.pathname.replace(/\/$/, "") === "/register";

  return (
    <>
      <header className="site-header">
        <a href="/">CompanyTasks</a>
        <a href="/register" aria-current={isRegister ? "page" : undefined}>Регистрация</a>
      </header>
      <main>
        {isRegister ? <Register /> : (
          <section className="card">
            <h1>Задачи сотрудников</h1>
            <a className="primary-link" href="/register">Зарегистрироваться</a>
          </section>
        )}
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
