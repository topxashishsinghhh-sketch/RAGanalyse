/** Admin college structure management for the consolidated Phase 3 model. */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  coursesApi,
  specializationsApi,
  subSpecializationsApi,
  admissionBatchesApi,
  yearsApi,
  semestersApi,
  sectionsApi,
  subjectGroupsApi,
  subjectsApi,
  Course,
  Specialization,
  SubSpecialization,
  AdmissionBatch,
  Year,
  Semester,
  Section,
  SubjectGroup,
  Subject,
} from '../../services/api';
import { cn } from '../../utils/helpers';
import {
  Plus,
  Edit,
  Trash2,
  Building2,
  GraduationCap,
  Hash,
  Calendar,
  Users,
  BookOpen,
} from 'lucide-react';

type EntityKey =
  | 'courses'
  | 'specializations'
  | 'subSpecializations'
  | 'admissionBatches'
  | 'years'
  | 'semesters'
  | 'sections'
  | 'subjectGroups'
  | 'subjects';

interface Field {
  name: string;
  label: string;
  type: 'text' | 'number' | 'textarea' | 'select' | 'checkbox';
  required?: boolean;
  nullable?: boolean;
  options?: { value: string; label: string }[];
  min?: number;
  max?: number;
}

interface Column<T> {
  key: string;
  label: string;
  render?: (item: T, data: Record<string, any>) => string;
}

interface CrudApi<T> {
  create: (data: any) => Promise<{ data: T }>;
  update: (id: number, data: any) => Promise<{ data: T }>;
  remove: (id: number) => Promise<{ data: void }>;
}

interface EntityManagerProps<T extends { id: number }> {
  title: string;
  singular: string;
  items: T[];
  fields: Field[];
  columns: Column<T>[];
  queryKey: string[];
  api: CrudApi<T>;
  data: Record<string, any>;
}

function EntityManager<T extends { id: number }>({
  title,
  singular,
  items,
  fields,
  columns,
  queryKey,
  api,
  data,
}: EntityManagerProps<T>) {
  const [showCreate, setShowCreate] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState<Record<string, any>>(() =>
    Object.fromEntries(fields.filter((field) => field.type === 'checkbox').map((field) => [field.name, 'true']))
  );
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: (payload: any) => api.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey });
      setShowCreate(false);
      setForm({});
      toast.success(`${singular} created`);
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: any }) => api.update(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey });
      setEditingId(null);
      setForm({});
      toast.success(`${singular} updated`);
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey });
      toast.success(`${singular} deleted`);
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const startEdit = (item: T) => {
    const next: Record<string, any> = {};
    for (const field of fields) {
      const value = (item as any)[field.name];
      if (field.type === 'checkbox') next[field.name] = value ? 'true' : 'false';
      else next[field.name] = value === null || value === undefined ? '' : String(value);
    }
    setForm(next);
    setEditingId(item.id);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload: Record<string, any> = {};
    for (const field of fields) {
      const raw = form[field.name];
      if (field.type === 'checkbox') payload[field.name] = raw === 'true';
      else if (field.type === 'number') {
        payload[field.name] = raw === '' ? (field.nullable ? null : undefined) : Number(raw);
      } else if (field.type === 'select') {
        payload[field.name] = raw === '' && field.nullable ? null : raw;
      } else {
        payload[field.name] = raw;
      }
    }
    if (editingId !== null) updateMutation.mutate({ id: editingId, payload });
    else createMutation.mutate(payload);
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">{title}</h2>
        <button
          onClick={() => {
            setShowCreate(true);
            setEditingId(null);
            setForm({});
          }}
          className="btn-primary text-sm"
        >
          <Plus className="h-4 w-4 mr-1" />
          Add {singular}
        </button>
      </div>

      <div className="table-container">
        <table className="table">
          <thead>
            <tr>
              {columns.map((column) => (
                <th key={column.key}>{column.label}</th>
              ))}
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 ? (
              <tr>
                <td colSpan={columns.length + 1} className="text-center py-8 text-gray-500">
                  No {title.toLowerCase()} yet
                </td>
              </tr>
            ) : (
              items.map((item) => (
                <tr key={item.id}>
                  {columns.map((column) => (
                    <td key={column.key}>
                      {column.render ? column.render(item, data) : String((item as any)[column.key] ?? '')}
                    </td>
                  ))}
                  <td className="text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button onClick={() => startEdit(item)} className="btn-ghost p-1" title="Edit">
                        <Edit className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => {
                          if (window.confirm(`Delete this ${singular}?`)) deleteMutation.mutate(item.id);
                        }}
                        className="btn-ghost p-1 text-red-600"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {(showCreate || editingId !== null) && (
        <div className="card p-4 border border-primary-200 bg-primary-50">
          <h3 className="font-medium mb-3">
            {editingId !== null ? `Edit ${singular}` : `Create ${singular}`}
          </h3>
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {fields.map((field) => (
                <div key={field.name} className={field.type === 'textarea' ? 'sm:col-span-2' : ''}>
                  <label className="label">
                    {field.label}
                    {field.required && ' *'}
                  </label>
                  {field.type === 'select' ? (
                    <select
                      value={form[field.name] ?? ''}
                      onChange={(e) => setForm({ ...form, [field.name]: e.target.value })}
                      className="input"
                      required={field.required}
                    >
                      <option value="">{field.nullable ? 'None' : 'Select...'}</option>
                      {field.options?.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  ) : field.type === 'checkbox' ? (
                    <label className="flex items-center gap-2 cursor-pointer pt-2">
                      <input
                        type="checkbox"
                        checked={form[field.name] === 'true'}
                        onChange={(e) =>
                          setForm({ ...form, [field.name]: e.target.checked ? 'true' : 'false' })
                        }
                        className="rounded border-gray-300"
                      />
                      <span>Enabled</span>
                    </label>
                  ) : field.type === 'textarea' ? (
                    <textarea
                      value={form[field.name] ?? ''}
                      onChange={(e) => setForm({ ...form, [field.name]: e.target.value })}
                      className="input"
                      rows={3}
                    />
                  ) : (
                    <input
                      type={field.type === 'number' ? 'number' : 'text'}
                      value={form[field.name] ?? ''}
                      onChange={(e) => setForm({ ...form, [field.name]: e.target.value })}
                      className="input"
                      required={field.required}
                      min={field.min}
                      max={field.max}
                    />
                  )}
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
              <button
                type="button"
                onClick={() => {
                  setShowCreate(false);
                  setEditingId(null);
                  setForm({});
                }}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button type="submit" className="btn-primary">
                {editingId !== null ? 'Save' : 'Create'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

function errorMessage(err: unknown): string {
  if (err instanceof Error) return err.message;
  return 'Something went wrong';
}

export function AdminStructurePage() {
  const [tab, setTab] = useState<EntityKey>('courses');

  const coursesQuery = useQuery({
    queryKey: ['structure', 'courses'],
    queryFn: async () => (await coursesApi.list()).data,
  });
  const specializationsQuery = useQuery({
    queryKey: ['structure', 'specializations'],
    queryFn: async () => (await specializationsApi.list()).data,
  });
  const subSpecializationsQuery = useQuery({
    queryKey: ['structure', 'subSpecializations'],
    queryFn: async () => (await subSpecializationsApi.list()).data,
  });
  const admissionBatchesQuery = useQuery({
    queryKey: ['structure', 'admissionBatches'],
    queryFn: async () => (await admissionBatchesApi.list()).data,
  });
  const yearsQuery = useQuery({
    queryKey: ['structure', 'years'],
    queryFn: async () => (await yearsApi.list()).data,
  });
  const semestersQuery = useQuery({
    queryKey: ['structure', 'semesters'],
    queryFn: async () => (await semestersApi.list()).data,
  });
  const sectionsQuery = useQuery({
    queryKey: ['structure', 'sections'],
    queryFn: async () => (await sectionsApi.list()).data,
  });
  const subjectGroupsQuery = useQuery({
    queryKey: ['structure', 'subjectGroups'],
    queryFn: async () => (await subjectGroupsApi.list()).data,
  });
  const subjectsQuery = useQuery({
    queryKey: ['structure', 'subjects'],
    queryFn: async () => (await subjectsApi.list()).data,
  });

  const data: Record<string, any> = {
    courses: coursesQuery.data ?? [],
    specializations: specializationsQuery.data ?? [],
    subSpecializations: subSpecializationsQuery.data ?? [],
    admissionBatches: admissionBatchesQuery.data ?? [],
    years: yearsQuery.data ?? [],
    semesters: semestersQuery.data ?? [],
    sections: sectionsQuery.data ?? [],
    subjectGroups: subjectGroupsQuery.data ?? [],
    subjects: subjectsQuery.data ?? [],
  };

  const courseOptions = data.courses.map((course: Course) => ({
    value: String(course.id),
    label: `${course.code} — ${course.name}`,
  }));
  const specializationOptions = data.specializations.map((item: Specialization) => ({
    value: String(item.id),
    label: `${item.code} — ${item.name}`,
  }));
  const subSpecializationOptions = data.subSpecializations.map((item: SubSpecialization) => ({
    value: String(item.id),
    label: `${item.code} — ${item.name}`,
  }));
  const admissionBatchOptions = data.admissionBatches.map((item: AdmissionBatch) => ({
    value: String(item.id),
    label: `${item.name} (${item.year})`,
  }));
  const yearOptions = data.years.map((item: Year) => ({
    value: String(item.id),
    label: item.name,
  }));
  const semesterOptions = data.semesters.map((item: Semester) => ({
    value: String(item.id),
    label: item.name,
  }));
  const subjectGroupOptions = data.subjectGroups.map((item: SubjectGroup) => ({
    value: String(item.id),
    label: item.name,
  }));

  const configs: Record<EntityKey, {
    title: string;
    singular: string;
    icon: typeof Building2;
    fields: Field[];
    columns: Column<any>[];
    api: CrudApi<any>;
  }> = {
    courses: {
      title: 'Courses',
      singular: 'course',
      icon: Building2,
      fields: [
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'code', label: 'Code', type: 'text', required: true },
        { name: 'description', label: 'Description', type: 'textarea' },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        { key: 'code', label: 'Code' },
        { key: 'name', label: 'Name' },
        {
          key: 'description',
          label: 'Description',
          render: (item: Course) => item.description || '—',
        },
        { key: 'is_active', label: 'Status', render: (item: Course) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: coursesApi,
    },
    specializations: {
      title: 'Specializations',
      singular: 'specialization',
      icon: GraduationCap,
      fields: [
        { name: 'course_id', label: 'Course', type: 'select', required: true, options: courseOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'code', label: 'Code', type: 'text', required: true },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'course_id',
          label: 'Course',
          render: (item: Specialization) =>
            data.courses.find((course: Course) => course.id === item.course_id)?.name ?? `#${item.course_id}`,
        },
        { key: 'code', label: 'Code' },
        { key: 'name', label: 'Name' },
        { key: 'is_active', label: 'Status', render: (item: Specialization) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: specializationsApi,
    },
    subSpecializations: {
      title: 'Sub-Specializations',
      singular: 'sub-specialization',
      icon: Hash,
      fields: [
        { name: 'specialization_id', label: 'Specialization', type: 'select', required: true, options: specializationOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'code', label: 'Code', type: 'text', required: true },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'specialization_id',
          label: 'Specialization',
          render: (item: SubSpecialization) =>
            data.specializations.find((item2: Specialization) => item2.id === item.specialization_id)?.name ??
            `#${item.specialization_id}`,
        },
        { key: 'code', label: 'Code' },
        { key: 'name', label: 'Name' },
        { key: 'is_active', label: 'Status', render: (item: SubSpecialization) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: subSpecializationsApi,
    },
    admissionBatches: {
      title: 'Admission Batches',
      singular: 'admission batch',
      icon: Calendar,
      fields: [
        { name: 'sub_specialization_id', label: 'Sub-Specialization', type: 'select', required: true, options: subSpecializationOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'year', label: 'Year', type: 'number', required: true, min: 1900, max: 2100 },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'sub_specialization_id',
          label: 'Sub-Specialization',
          render: (item: AdmissionBatch) =>
            data.subSpecializations.find(
              (item2: SubSpecialization) => item2.id === item.sub_specialization_id
            )?.name ?? `#${item.sub_specialization_id}`,
        },
        { key: 'name', label: 'Name' },
        { key: 'year', label: 'Year' },
        { key: 'is_active', label: 'Status', render: (item: AdmissionBatch) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: admissionBatchesApi,
    },
    years: {
      title: 'Years',
      singular: 'year',
      icon: Calendar,
      fields: [
        { name: 'admission_batch_id', label: 'Admission Batch', type: 'select', required: true, options: admissionBatchOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'admission_batch_id',
          label: 'Admission Batch',
          render: (item: Year) =>
            data.admissionBatches.find(
              (item2: AdmissionBatch) => item2.id === item.admission_batch_id
            )?.name ?? `#${item.admission_batch_id}`,
        },
        { key: 'name', label: 'Name' },
        { key: 'is_active', label: 'Status', render: (item: Year) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: yearsApi,
    },
    semesters: {
      title: 'Semesters',
      singular: 'semester',
      icon: Users,
      fields: [
        { name: 'year_id', label: 'Year', type: 'select', required: true, options: yearOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'year_id',
          label: 'Year',
          render: (item: Semester) =>
            data.years.find((item2: Year) => item2.id === item.year_id)?.name ?? `#${item.year_id}`,
        },
        { key: 'name', label: 'Name' },
        { key: 'is_active', label: 'Status', render: (item: Semester) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: semestersApi,
    },
    sections: {
      title: 'Sections',
      singular: 'section',
      icon: Users,
      fields: [
        { name: 'semester_id', label: 'Semester', type: 'select', required: true, options: semesterOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'semester_id',
          label: 'Semester',
          render: (item: Section) =>
            data.semesters.find((item2: Semester) => item2.id === item.semester_id)?.name ?? `#${item.semester_id}`,
        },
        { key: 'name', label: 'Name' },
        { key: 'is_active', label: 'Status', render: (item: Section) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: sectionsApi,
    },
    subjectGroups: {
      title: 'Subject Groups',
      singular: 'subject group',
      icon: BookOpen,
      fields: [
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'description', label: 'Description', type: 'textarea' },
      ],
      columns: [
        { key: 'name', label: 'Name' },
        {
          key: 'description',
          label: 'Description',
          render: (item: SubjectGroup) => item.description || '—',
        },
      ],
      api: subjectGroupsApi,
    },
    subjects: {
      title: 'Subjects',
      singular: 'subject',
      icon: BookOpen,
      fields: [
        { name: 'course_id', label: 'Course', type: 'select', required: true, options: courseOptions },
        { name: 'group_id', label: 'Subject Group', type: 'select', nullable: true, options: subjectGroupOptions },
        { name: 'name', label: 'Name', type: 'text', required: true },
        { name: 'code', label: 'Code', type: 'text', required: true },
        { name: 'subject_type', label: 'Type', type: 'select', required: true, options: [
          { value: 'core', label: 'Core' },
          { value: 'elective', label: 'Elective' },
        ] },
        { name: 'is_active', label: 'Active', type: 'checkbox' },
      ],
      columns: [
        {
          key: 'course_id',
          label: 'Course',
          render: (item: Subject) =>
            data.courses.find((course: Course) => course.id === item.course_id)?.name ?? `#${item.course_id}`,
        },
        {
          key: 'group_id',
          label: 'Group',
          render: (item: Subject) =>
            item.group_id === null || item.group_id === undefined
              ? '—'
              : data.subjectGroups.find((item2: SubjectGroup) => item2.id === item.group_id)?.name ?? `#${item.group_id}`,
        },
        { key: 'code', label: 'Code' },
        { key: 'name', label: 'Name' },
        { key: 'subject_type', label: 'Type' },
        { key: 'is_active', label: 'Status', render: (item: Subject) => (item.is_active ? 'Active' : 'Inactive') },
      ],
      api: subjectsApi,
    },
  };

  const tabs: { key: EntityKey; label: string; icon: typeof Building2 }[] = [
    { key: 'courses', label: 'Courses', icon: Building2 },
    { key: 'specializations', label: 'Specializations', icon: GraduationCap },
    { key: 'subSpecializations', label: 'Sub-Specializations', icon: Hash },
    { key: 'admissionBatches', label: 'Admission Batches', icon: Calendar },
    { key: 'years', label: 'Years', icon: Calendar },
    { key: 'semesters', label: 'Semesters', icon: Users },
    { key: 'sections', label: 'Sections', icon: Users },
    { key: 'subjectGroups', label: 'Subject Groups', icon: BookOpen },
    { key: 'subjects', label: 'Subjects', icon: BookOpen },
  ];

  const config = configs[tab];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">College Structure</h1>
        <p className="text-gray-500">
          Manage courses, specializations, batches, years, semesters, sections and subjects.
        </p>
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-gray-200 overflow-x-auto">
          <nav className="flex -mb-px min-w-max" aria-label="Structure tabs">
            {tabs.map((item) => (
              <button
                key={item.key}
                onClick={() => setTab(item.key)}
                className={cn(
                  'px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap',
                  tab === item.key
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                )}
              >
                <item.icon className="h-4 w-4 inline mr-1" />
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="p-4">
          <EntityManager
            key={tab}
            title={config.title}
            singular={config.singular}
            items={(data[tab] ?? []) as any}
            fields={config.fields}
            columns={config.columns}
            queryKey={['structure', tab]}
            api={config.api}
            data={data}
          />
        </div>
      </div>
    </div>
  );
}