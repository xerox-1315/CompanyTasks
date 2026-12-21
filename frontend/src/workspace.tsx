import { useEffect, useState, type FormEvent } from "react";

import { api, ApiError, signOut } from "./api";

const statuses = { new: "Новая", in_progress: "В работе", done: "Выполнена" };
const roleOptions = ["user", "moderator", "admin"] as const;

type Employee = { id: number; login: string; roles: string[] };
type Account = Employee & { permissions: string[] };
type Task = {
  id: number;
  title: string;
  description: string | null;
  assignee_id: number;
  assignee_login: string;
  status: keyof typeof statuses;
};

function TaskForm({
  task, employees, busy, onSubmit, onCancel,
}: {
  task: Task | null;
  employees: Employee[];
  busy: boolean;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onCancel: () => void;
}) {
  return (
    <form className="task-form" onSubmit={onSubmit}>
      <label className="field">
        Название
        <input name="title" defaultValue={task?.title} maxLength={200} required />
      </label>
      <label className="field">
        Описание
        <textarea name="description" rows={3} defaultValue={task?.description ?? ""} />
      </label>
      <div className="form-row">
        <label className="field">
          Исполнитель
          <select name="assignee_id" defaultValue={task?.assignee_id ?? ""} required>
            <option value="" disabled>Выберите сотрудника</option>
            {employees.map(employee => (
              <option key={employee.id} value={employee.id}>{employee.login}</option>
            ))}
          </select>
        </label>
        <label className="field">
          Статус
          <select name="status" defaultValue={task?.status ?? "new"}>
            {Object.entries(statuses).map(([value, name]) => (
              <option key={value} value={value}>{name}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="actions">
        <button type="submit" disabled={busy}>Сохранить</button>
        <button type="button" className="secondary" onClick={onCancel} disabled={busy}>Отмена</button>
      </div>
    </form>
  );
}

export function Workspace() {
  const [account, setAccount] = useState<Account | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [form, setForm] = useState<{ task: Task | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{ text: string; error?: boolean } | null>(null);

  function showError(error: unknown) {
    if (error instanceof ApiError && error.status === 401) {
      signOut();
      return;
    }
    setNotice({
      text: error instanceof ApiError ? error.message : "Не удалось связаться с сервером.",
      error: true,
    });
  }

  async function load() {
    const user = await api<Account>("/me");
    const [taskList, employeeList] = await Promise.all([
      api<Task[]>("/tasks"),
      user.permissions.some(permission => permission === "tasks:create" || permission === "roles:manage")
        ? api<Employee[]>("/users")
        : Promise.resolve([]),
    ]);
    setAccount(user);
    setTasks(taskList);
    setEmployees(employeeList);
  }

  useEffect(() => { void load().catch(showError); }, []);

  function has(permission: string) {
    return account?.permissions.includes(permission) ?? false;
  }

  async function change(action: () => Promise<unknown>, message: string) {
    setBusy(true);
    setNotice(null);
    try {
      await action();
      await load();
      setNotice({ text: message });
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
    }
  }

  function saveTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const id = form?.task?.id;
    void change(async () => {
      await api(id ? `/tasks/${id}` : "/tasks", {
        method: id ? "PUT" : "POST",
        body: JSON.stringify({
          title: values.get("title"),
          description: String(values.get("description")).trim() || null,
          assignee_id: Number(values.get("assignee_id")),
          status: values.get("status"),
        }),
      });
      setForm(null);
    }, "Задача сохранена.");
  }

  function deleteTask(task: Task) {
    if (!window.confirm(`Удалить задачу «${task.title}»?`)) return;
    void change(async () => {
      await api(`/tasks/${task.id}`, { method: "DELETE" });
      if (form?.task?.id === task.id) setForm(null);
    }, "Задача удалена.");
  }

  function saveRoles(event: FormEvent<HTMLFormElement>, employee: Employee) {
    event.preventDefault();
    const roles = new FormData(event.currentTarget).getAll("roles");
    if (!roles.length) {
      setNotice({ text: "Выберите хотя бы одну роль.", error: true });
      return;
    }
    void change(() => api(`/users/${employee.id}/roles`, {
      method: "PUT",
      body: JSON.stringify({ roles }),
    }), `Роли пользователя ${employee.login} обновлены.`);
  }

  return (
    <div className="workspace">
      <section className="panel">
        <div className="section-heading">
          <div>
            <h1>Задачи сотрудников</h1>
            {account && <p className="meta">{account.login} · {account.roles.join(", ")}</p>}
          </div>
          {has("tasks:create") && (
            <button type="button" disabled={busy} onClick={() => setForm({ task: null })}>
              Создать задачу
            </button>
          )}
        </div>
        <div aria-live="polite">
          {notice && <p className={notice.error ? "notice error" : "notice success"}>{notice.text}</p>}
        </div>
        {!account && !notice && <p>Загружаем задачи…</p>}
        {form && (form.task ? has("tasks:update") : has("tasks:create")) && (
          <TaskForm
            key={form.task?.id ?? "new"}
            task={form.task}
            employees={employees}
            busy={busy}
            onSubmit={saveTask}
            onCancel={() => setForm(null)}
          />
        )}
        {account && tasks.length === 0 && <p className="meta">Задач пока нет.</p>}
        <ul className="task-list">
          {tasks.map(task => (
            <li key={task.id}>
              <div className="section-heading">
                <h2>{task.title}</h2>
                <span className="status">{statuses[task.status]}</span>
              </div>
              {task.description && <p className="task-description">{task.description}</p>}
              <p className="meta">Исполнитель — {task.assignee_login}</p>
              <div className="actions">
                {has("tasks:update") && (
                  <button type="button" className="secondary" disabled={busy} onClick={() => setForm({ task })}>
                    Редактировать
                  </button>
                )}
                {has("tasks:delete") && (
                  <button type="button" className="danger" disabled={busy} onClick={() => deleteTask(task)}>
                    Удалить
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>
      {has("roles:manage") && (
        <section className="panel">
          <h2>Роли сотрудников</h2>
          <ul className="employee-list">
            {employees.map(employee => (
              <li key={employee.id}>
                <form key={employee.roles.join(",")} className="role-form" onSubmit={event => saveRoles(event, employee)}>
                  <strong>{employee.login}</strong>
                  <div className="actions">
                    {roleOptions.map(role => (
                      <label key={role} className="role-option">
                        <input type="checkbox" name="roles" value={role} defaultChecked={employee.roles.includes(role)} />
                        {role}
                      </label>
                    ))}
                    <button className="secondary" type="submit" disabled={busy}>Сохранить роли</button>
                  </div>
                </form>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
