"use client";

import { FormEvent, useMemo, useState } from "react";

import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAdminActivity, useAdminCalendar, useAdminUsers } from "@/hooks/useAdmin";
import {
  formatActivityDescription,
  formatActivityReference,
  getActivityBadge,
} from "@/lib/activity";
import { getUserRole } from "@/lib/auth";
import { getApiErrorMessage } from "@/lib/errors";
import { SUBJECT_OPTIONS, SubjectValue, subjectLabel } from "@/lib/subjects";
import type { AdminUserItem } from "@/types/admin";
import { formatDateTime, statusLabel } from "@/lib/utils";

export default function AdminPage() {
  const role = getUserRole();
  const { users, isLoading, createUser, setUserStatus, updateUser } = useAdminUsers();
  const { activity, isLoading: loadingActivity } = useAdminActivity();
  const { events, isLoading: loadingCalendar } = useAdminCalendar();

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [newRole, setNewRole] = useState<"professor" | "coordenador">("professor");
  const [newSubject, setNewSubject] = useState<SubjectValue>("matematica");
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [editingUser, setEditingUser] = useState<AdminUserItem | null>(null);
  const [editName, setEditName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editRole, setEditRole] = useState<"professor" | "coordenador">("professor");
  const [editSubject, setEditSubject] = useState<SubjectValue>("matematica");
  const [editPassword, setEditPassword] = useState("");
  const [showEditPassword, setShowEditPassword] = useState(false);
  const [editSaving, setEditSaving] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);
  const [selectedTeacher, setSelectedTeacher] = useState<string>("all");
  const [activityStartDate, setActivityStartDate] = useState("");
  const [activityEndDate, setActivityEndDate] = useState("");
  const [calendarStartDate, setCalendarStartDate] = useState("");
  const [calendarEndDate, setCalendarEndDate] = useState("");

  const teacherOptions = useMemo(() => {
    const uniqueNames = Array.from(new Set(activity.map((item) => item.actor_name))).sort((a, b) =>
      a.localeCompare(b)
    );

    return uniqueNames.map((name) => {
      const teacherUser = users.find((user) => user.full_name === name && user.role === "professor");
      const label = teacherUser
        ? `${name} (${subjectLabel(teacherUser.designated_subject)})`
        : name;
      return {
        value: name,
        label,
      };
    });
  }, [activity, users]);

  const filteredActivity = useMemo(() => {
    return activity.filter((item) => {
      const createdAt = new Date(item.created_at);
      const startOk = activityStartDate
        ? createdAt >= new Date(`${activityStartDate}T00:00:00`)
        : true;
      const endOk = activityEndDate
        ? createdAt <= new Date(`${activityEndDate}T23:59:59`)
        : true;
      const teacherOk = selectedTeacher === "all" ? true : item.actor_name === selectedTeacher;
      return startOk && endOk && teacherOk;
    });
  }, [activity, activityEndDate, activityStartDate, selectedTeacher]);

  const orderedEvents = useMemo(
    () => [...events].sort((a, b) => b.scheduled_at.localeCompare(a.scheduled_at)),
    [events]
  );

  const filteredCalendar = useMemo(() => {
    return orderedEvents.filter((event) => {
      const scheduledAt = new Date(event.scheduled_at);
      const startOk = calendarStartDate
        ? scheduledAt >= new Date(`${calendarStartDate}T00:00:00`)
        : true;
      const endOk = calendarEndDate
        ? scheduledAt <= new Date(`${calendarEndDate}T23:59:59`)
        : true;
      const teacherOk = selectedTeacher === "all" ? true : event.teacher_name === selectedTeacher;
      return startOk && endOk && teacherOk;
    });
  }, [calendarEndDate, calendarStartDate, orderedEvents, selectedTeacher]);

  const metrics = useMemo(() => {
    const now = new Date();
    const last7Days = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
    const last30Days = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);

    const activeAccounts = users.filter((u) => u.is_active).length;
    const professorAccounts = users.filter((u) => u.role === "professor").length;
    const changesLast7Days = activity.filter((a) => new Date(a.created_at) >= last7Days).length;
    const examsLast30Days = events.filter((e) => new Date(e.scheduled_at) >= last30Days).length;

    return { activeAccounts, professorAccounts, changesLast7Days, examsLast30Days };
  }, [activity, events, users]);

  const professorSubjectSummary = useMemo(() => {
    const counts = new Map<string, number>();

    for (const user of users) {
      if (user.role !== "professor") {
        continue;
      }

      const key = user.designated_subject ?? "nao_definida";
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }

    const summary: Array<{ key: string; label: string; count: number }> = SUBJECT_OPTIONS.map((subject) => ({
      key: subject.value,
      label: subject.label,
      count: counts.get(subject.value) ?? 0,
    })).filter((item) => item.count > 0);

    const undefinedCount = counts.get("nao_definida") ?? 0;
    if (undefinedCount > 0) {
      summary.push({
        key: "nao_definida",
        label: subjectLabel(null),
        count: undefinedCount,
      });
    }

    return summary.sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  }, [users]);

  if (role !== "coordenador") {
    return (
      <div className="bg-white border border-red-200 rounded-lg p-6">
        <h1 className="text-xl font-bold text-red-700 mb-2">Acesso restrito</h1>
        <p className="text-red-600">Somente administradores podem acessar esta seção.</p>
      </div>
    );
  }

  const handleCreateAccount = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);

    try {
      await createUser({
        email,
        full_name: fullName,
        password,
        role: newRole,
        designated_subject: newRole === "professor" ? newSubject : null,
      });
      setEmail("");
      setFullName("");
      setPassword("");
      setNewRole("professor");
      setNewSubject("matematica");
    } catch (err: unknown) {
      setFormError(getApiErrorMessage(err, "Não foi possível criar a conta"));
    } finally {
      setSaving(false);
    }
  };

  const openEditModal = (user: AdminUserItem) => {
    setEditingUser(user);
    setEditName(user.full_name);
    setEditEmail(user.email);
    setEditRole(user.role);
    setEditSubject((user.designated_subject as SubjectValue | null) ?? "matematica");
    setEditPassword("");
    setShowEditPassword(false);
    setEditError(null);
  };

  const closeEditModal = () => {
    if (editSaving) {
      return;
    }
    setEditingUser(null);
    setEditError(null);
  };

  const handleUpdateUser = async (e: FormEvent) => {
    e.preventDefault();
    if (!editingUser) {
      return;
    }

    setEditSaving(true);
    setEditError(null);
    try {
      await updateUser(editingUser.id, {
        full_name: editName,
        email: editEmail,
        role: editRole,
        designated_subject: editRole === "professor" ? editSubject : null,
        password: editPassword.trim() ? editPassword : undefined,
      });
      setEditingUser(null);
    } catch (err: unknown) {
      setEditError(getApiErrorMessage(err, "Nao foi possivel atualizar o usuario"));
    } finally {
      setEditSaving(false);
    }
  };

  return (
    <div className="space-y-8">
      <section className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <p className="text-sm text-gray-500">Contas ativas</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{metrics.activeAccounts}</p>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <p className="text-sm text-gray-500">Professores cadastrados</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{metrics.professorAccounts}</p>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <p className="text-sm text-gray-500">Alterações (7 dias)</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{metrics.changesLast7Days}</p>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <p className="text-sm text-gray-500">Avaliações (30 dias)</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{metrics.examsLast30Days}</p>
        </div>
      </section>

      <section className="bg-white border border-gray-200 rounded-lg p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Administração da Escola</h1>
        <p className="text-gray-600 mb-6">
          Crie e desative contas, acompanhe alterações feitas por professores e visualize o
          calendário de avaliações da escola.
        </p>

        <div className="mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Professores por matéria</h2>
          {professorSubjectSummary.length === 0 ? (
            <p className="text-sm text-gray-500">Ainda não há professores vinculados a matérias.</p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {professorSubjectSummary.map((item) => (
                <div
                  key={item.key}
                  className="border border-gray-200 rounded-lg px-4 py-3 bg-gray-50"
                >
                  <p className="text-xs text-gray-500">Matéria</p>
                  <p className="text-sm font-semibold text-gray-900">{item.label}</p>
                  <p className="text-xs text-gray-600 mt-1">{item.count} professor(es)</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <h2 className="text-lg font-semibold text-gray-900 mb-4">Criar nova conta</h2>
        <form onSubmit={handleCreateAccount} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Input
            label="Nome"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
          <Input
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <Input
            label="Senha"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-1">Perfil</label>
            <select
              value={newRole}
              onChange={(e) => setNewRole(e.target.value as "professor" | "coordenador")}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="professor">Professor(a)</option>
              <option value="coordenador">Coordenador(a)</option>
            </select>
          </div>

          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-1">Materia designada</label>
            <select
              value={newSubject}
              onChange={(e) => setNewSubject(e.target.value as SubjectValue)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              disabled={newRole !== "professor"}
            >
              {SUBJECT_OPTIONS.map((subject) => (
                <option key={subject.value} value={subject.value}>
                  {subject.label}
                </option>
              ))}
            </select>
            <p className="text-xs text-gray-500 mt-1">
              {newRole === "professor"
                ? "Materia principal para vincular o professor nas visoes administrativas."
                : "Disponivel apenas para contas de professor."}
            </p>
          </div>

          <div className="md:col-span-2">
            {formError ? <p className="text-red-600 text-sm mb-3">{formError}</p> : null}
            <Button type="submit" loading={saving}>
              Criar Conta
            </Button>
          </div>
        </form>
      </section>

      <section className="bg-white border border-gray-200 rounded-lg p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Contas da escola</h2>
        {isLoading ? (
          <p className="text-gray-500">Carregando contas...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-3 py-2">Nome</th>
                  <th className="text-left px-3 py-2">Email</th>
                  <th className="text-left px-3 py-2">Perfil</th>
                  <th className="text-left px-3 py-2">Materia</th>
                  <th className="text-left px-3 py-2">Status</th>
                  <th className="text-left px-3 py-2">Ações</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id} className="border-t border-gray-100">
                    <td className="px-3 py-2">{user.full_name}</td>
                    <td className="px-3 py-2 text-gray-600">{user.email}</td>
                    <td className="px-3 py-2 capitalize">{user.role}</td>
                    <td className="px-3 py-2 text-gray-700">
                      {user.role === "professor" ? subjectLabel(user.designated_subject) : "-"}
                    </td>
                    <td className="px-3 py-2">
                      <span
                        className={`text-xs px-2 py-1 rounded-full ${
                          user.is_active
                            ? "bg-green-100 text-green-700"
                            : "bg-red-100 text-red-700"
                        }`}
                      >
                        {user.is_active ? "Ativa" : "Desativada"}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-2">
                        <Button variant="secondary" onClick={() => openEditModal(user)}>
                          Editar
                        </Button>
                        <Button
                          variant={user.is_active ? "danger" : "secondary"}
                          onClick={() => setUserStatus(user.id, !user.is_active)}
                        >
                          {user.is_active ? "Desativar" : "Ativar"}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="bg-white border border-gray-200 rounded-lg p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Alterações dos professores</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          <div>
            <label className="block text-xs text-gray-600 mb-1">Professor</label>
            <select
              value={selectedTeacher}
              onChange={(e) => setSelectedTeacher(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="all">Todos</option>
              {teacherOptions.map((teacher) => (
                <option key={teacher.value} value={teacher.value}>
                  {teacher.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-600 mb-1">Data inicial</label>
            <input
              type="date"
              value={activityStartDate}
              onChange={(e) => setActivityStartDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-600 mb-1">Data final</label>
            <input
              type="date"
              value={activityEndDate}
              onChange={(e) => setActivityEndDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
        </div>
        {loadingActivity ? (
          <p className="text-gray-500">Carregando histórico...</p>
        ) : filteredActivity.length === 0 ? (
          <p className="text-gray-500">Ainda não há alterações registradas.</p>
        ) : (
          <div className="space-y-3">
            {filteredActivity.map((item) => {
              const badge = getActivityBadge(item);
              return (
                <div key={item.id} className="border border-gray-200 rounded-lg p-3">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <p className="text-sm font-medium text-gray-900">
                      {item.actor_name} ({item.actor_email ?? "sem email"})
                    </p>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full font-medium ${badge.className}`}
                    >
                      {badge.label}
                    </span>
                  </div>
                  {item.actor_subject ? (
                    <p className="text-xs text-gray-500 mb-1">
                      Materia do professor: {subjectLabel(item.actor_subject)}
                    </p>
                  ) : null}
                  <p className="text-sm text-gray-700">{formatActivityDescription(item)}</p>
                  <p className="text-xs text-gray-500">{formatActivityReference(item)}</p>
                  <p className="text-xs text-gray-500">{formatDateTime(item.created_at)}</p>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section className="bg-white border border-gray-200 rounded-lg p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Calendário de avaliações</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-4">
          <div>
            <label className="block text-xs text-gray-600 mb-1">Data inicial</label>
            <input
              type="date"
              value={calendarStartDate}
              onChange={(e) => setCalendarStartDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-600 mb-1">Data final</label>
            <input
              type="date"
              value={calendarEndDate}
              onChange={(e) => setCalendarEndDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
        </div>
        {loadingCalendar ? (
          <p className="text-gray-500">Carregando calendário...</p>
        ) : filteredCalendar.length === 0 ? (
          <p className="text-gray-500">Nenhuma avaliação registrada.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-3 py-2">Data</th>
                  <th className="text-left px-3 py-2">Avaliação</th>
                  <th className="text-left px-3 py-2">Turma</th>
                  <th className="text-left px-3 py-2">Professor</th>
                  <th className="text-left px-3 py-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {filteredCalendar.map((event) => (
                  <tr key={event.exam_id} className="border-t border-gray-100">
                    <td className="px-3 py-2 text-gray-600">{formatDateTime(event.scheduled_at)}</td>
                    <td className="px-3 py-2">{event.title}</td>
                    <td className="px-3 py-2">{event.class_name}</td>
                    <td className="px-3 py-2">
                      <p>{event.teacher_name}</p>
                      {event.teacher_subject ? (
                        <p className="text-xs text-gray-500">{subjectLabel(event.teacher_subject)}</p>
                      ) : null}
                    </td>
                    <td className="px-3 py-2">{statusLabel(event.status)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {editingUser ? (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg shadow-xl w-full max-w-xl p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Editar professor/dados</h3>
            <form onSubmit={handleUpdateUser} className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input label="Nome" value={editName} onChange={(e) => setEditName(e.target.value)} required />
              <Input
                label="Email"
                type="email"
                value={editEmail}
                onChange={(e) => setEditEmail(e.target.value)}
                required
              />

              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-1">Perfil</label>
                <select
                  value={editRole}
                  onChange={(e) => setEditRole(e.target.value as "professor" | "coordenador")}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                >
                  <option value="professor">Professor(a)</option>
                  <option value="coordenador">Coordenador(a)</option>
                </select>
              </div>

              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-1">Materia designada</label>
                <select
                  value={editSubject}
                  onChange={(e) => setEditSubject(e.target.value as SubjectValue)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                  disabled={editRole !== "professor"}
                >
                  {SUBJECT_OPTIONS.map((subject) => (
                    <option key={subject.value} value={subject.value}>
                      {subject.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-2 mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-1">Nova senha (opcional)</label>
                <input
                  type={showEditPassword ? "text" : "password"}
                  value={editPassword}
                  onChange={(e) => setEditPassword(e.target.value)}
                  placeholder="Deixe em branco para manter a senha atual"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
                <label className="mt-2 inline-flex items-center gap-2 text-sm text-gray-600">
                  <input
                    type="checkbox"
                    checked={showEditPassword}
                    onChange={(e) => setShowEditPassword(e.target.checked)}
                  />
                  Mostrar senha digitada
                </label>
              </div>

              <div className="md:col-span-2 flex items-center justify-end gap-2">
                {editError ? <p className="text-sm text-red-600 mr-auto">{editError}</p> : null}
                <Button type="button" variant="secondary" onClick={closeEditModal}>
                  Cancelar
                </Button>
                <Button type="submit" loading={editSaving}>
                  Salvar alteracoes
                </Button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
}
