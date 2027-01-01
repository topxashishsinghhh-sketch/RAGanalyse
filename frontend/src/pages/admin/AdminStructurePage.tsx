/** Admin college structure management page */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { programsApi, branchesApi, subBranchesApi, admissionYearsApi, semestersApi, sectionsApi, academicGroupsApi } from '../../services/api';
import { cn } from '../../utils/helpers';
import { AcademicGroupTree } from '../../types';
import { Plus, Edit, Trash2, Building2, GraduationCap, Calendar, Hash, Users } from 'lucide-react';

type StructureType = 'programs' | 'branches' | 'subBranches' | 'admissionYears' | 'semesters' | 'sections' | 'academicGroups';

export function AdminStructurePage() {
  const [activeTab, setActiveTab] = useState<StructureType>('programs');
  const queryClient = useQueryClient();

  // Programs
  const { data: programsData } = useQuery({ queryKey: ['programs'], queryFn: () => programsApi.list({ page_size: 100 }) });
  const createProgramMutation = useMutation({ mutationFn: (data: any) => programsApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['programs'] }) });
  const updateProgramMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => programsApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['programs'] }) });
  const deleteProgramMutation = useMutation({ mutationFn: (id: string) => programsApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['programs'] }) });

  // Branches
  const { data: branchesData } = useQuery({ queryKey: ['branches'], queryFn: () => branchesApi.list({ page_size: 100 }) });
  const createBranchMutation = useMutation({ mutationFn: (data: any) => branchesApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['branches'] }) });
  const updateBranchMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => branchesApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['branches'] }) });
  const deleteBranchMutation = useMutation({ mutationFn: (id: string) => branchesApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['branches'] }) });

  // Sub-branches
  const { data: subBranchesData } = useQuery({ queryKey: ['sub-branches'], queryFn: () => subBranchesApi.list({ page_size: 100 }) });
  const createSubBranchMutation = useMutation({ mutationFn: (data: any) => subBranchesApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sub-branches'] }) });
  const updateSubBranchMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => subBranchesApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sub-branches'] }) });
  const deleteSubBranchMutation = useMutation({ mutationFn: (id: string) => subBranchesApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sub-branches'] }) });

  // Admission Years
  const { data: admissionYearsData } = useQuery({ queryKey: ['admission-years'], queryFn: () => admissionYearsApi.list({ page_size: 100 }) });
  const createAdmissionYearMutation = useMutation({ mutationFn: (data: any) => admissionYearsApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admission-years'] }) });
  const updateAdmissionYearMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => admissionYearsApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admission-years'] }) });
  const deleteAdmissionYearMutation = useMutation({ mutationFn: (id: string) => admissionYearsApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admission-years'] }) });

  // Semesters
  const { data: semestersData } = useQuery({ queryKey: ['semesters'], queryFn: () => semestersApi.list({ page_size: 100 }) });
  const createSemesterMutation = useMutation({ mutationFn: (data: any) => semestersApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['semesters'] }) });
  const updateSemesterMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => semestersApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['semesters'] }) });
  const deleteSemesterMutation = useMutation({ mutationFn: (id: string) => semestersApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['semesters'] }) });

  // Sections
  const { data: sectionsData } = useQuery({ queryKey: ['sections'], queryFn: () => sectionsApi.list({ page_size: 100 }) });
  const createSectionMutation = useMutation({ mutationFn: (data: any) => sectionsApi.create(data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sections'] }) });
  const updateSectionMutation = useMutation({ mutationFn: ({ id, data }: { id: string; data: any }) => sectionsApi.update(id, data), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sections'] }) });
  const deleteSectionMutation = useMutation({ mutationFn: (id: string) => sectionsApi.delete(id), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sections'] }) });

  // Academic Groups
  const { data: academicGroupsData } = useQuery({ queryKey: ['academic-groups-tree'], queryFn: () => academicGroupsApi.tree() });

  const tabs = [
    { id: 'programs', label: 'Programs', icon: Building2 },
    { id: 'branches', label: 'Branches', icon: GraduationCap },
    { id: 'subBranches', label: 'Sub-Branches', icon: Hash },
    { id: 'admissionYears', label: 'Admission Years', icon: Calendar },
    { id: 'semesters', label: 'Semesters', icon: Calendar },
    { id: 'sections', label: 'Sections', icon: Users },
    { id: 'academicGroups', label: 'Academic Groups', icon: Users },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">College Structure</h1>
        <p className="text-gray-500">Manage programs, branches, semesters, and academic groups</p>
      </div>

      {/* Tabs */}
      <div className="card overflow-hidden">
        <div className="border-b border-gray-200 overflow-x-auto">
          <nav className="flex -mb-px min-w-max" aria-label="Structure tabs">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as StructureType)}
                className={cn(
                  'px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap',
                  activeTab === tab.id
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                )}
              >
                <tab.icon className="h-4 w-4 inline mr-1" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Tab Content */}
        <div className="p-4">
          {activeTab === 'programs' && (
            <StructureTable
              title="Programs"
              items={programsData?.items || []}
              columns={[
                { key: 'code', label: 'Code' },
                { key: 'name', label: 'Name' },
                { key: 'has_branches', label: 'Has Branches', render: (v: boolean) => v ? 'Yes' : 'No' },
                { key: 'has_sub_branches', label: 'Has Sub-Branches', render: (v: boolean) => v ? 'Yes' : 'No' },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createProgramMutation.mutate(data)}
              onUpdate={(id, data) => updateProgramMutation.mutate({ id, data })}
              onDelete={(id) => deleteProgramMutation.mutate(id)}
              createFields={[
                { name: 'code', label: 'Code *', type: 'text', required: true },
                { name: 'name', label: 'Name *', type: 'text', required: true },
                { name: 'description', label: 'Description', type: 'textarea' },
                { name: 'has_branches', label: 'Has Branches', type: 'checkbox' },
                { name: 'has_sub_branches', label: 'Has Sub-Branches', type: 'checkbox' },
              ]}
            />
          )}

          {activeTab === 'branches' && (
            <StructureTable
              title="Branches"
              items={branchesData?.items || []}
              columns={[
                { key: 'code', label: 'Code' },
                { key: 'name', label: 'Name' },
                { key: 'program_id', label: 'Program', render: (v: string) => programsData?.items.find((p: { id: string; name: string }) => p.id === v)?.name || v },
                { key: 'has_sub_branches', label: 'Has Sub-Branches', render: (v: boolean) => v ? 'Yes' : 'No' },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createBranchMutation.mutate(data)}
              onUpdate={(id, data) => updateBranchMutation.mutate({ id, data })}
              onDelete={(id) => deleteBranchMutation.mutate(id)}
              createFields={[
                { name: 'program_id', label: 'Program *', type: 'select', options: programsData?.items.map((p: { id: string; name: string }) => ({ value: p.id, label: p.name })) || [], required: true },
                { name: 'code', label: 'Code *', type: 'text', required: true },
                { name: 'name', label: 'Name *', type: 'text', required: true },
                { name: 'description', label: 'Description', type: 'textarea' },
                { name: 'has_sub_branches', label: 'Has Sub-Branches', type: 'checkbox' },
              ]}
            />
          )}

          {activeTab === 'subBranches' && (
            <StructureTable
              title="Sub-Branches"
              items={subBranchesData?.items || []}
              columns={[
                { key: 'code', label: 'Code' },
                { key: 'name', label: 'Name' },
                { key: 'branch_id', label: 'Branch', render: (v: string) => branchesData?.items.find((b: { id: string; name: string }) => b.id === v)?.name || v },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createSubBranchMutation.mutate(data)}
              onUpdate={(id, data) => updateSubBranchMutation.mutate({ id, data })}
              onDelete={(id) => deleteSubBranchMutation.mutate(id)}
              createFields={[
                { name: 'branch_id', label: 'Branch *', type: 'select', options: branchesData?.items.map((b: { id: string; name: string }) => ({ value: b.id, label: b.name })) || [], required: true },
                { name: 'code', label: 'Code *', type: 'text', required: true },
                { name: 'name', label: 'Name *', type: 'text', required: true },
                { name: 'description', label: 'Description', type: 'textarea' },
              ]}
            />
          )}

          {activeTab === 'admissionYears' && (
            <StructureTable
              title="Admission Years"
              items={admissionYearsData?.items || []}
              columns={[
                { key: 'year', label: 'Year' },
                { key: 'program_id', label: 'Program', render: (v: string) => programsData?.items.find((p: { id: string; name: string }) => p.id === v)?.name || v },
                { key: 'branch_id', label: 'Branch', render: (v: string | null) => v ? branchesData?.items.find((b: { id: string; name: string }) => b.id === v)?.name || v : 'All' },
                { key: 'sub_branch_id', label: 'Sub-Branch', render: (v: string | null) => v ? subBranchesData?.items.find((s: { id: string; name: string }) => s.id === v)?.name || v : 'All' },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createAdmissionYearMutation.mutate(data)}
              onUpdate={(id, data) => updateAdmissionYearMutation.mutate({ id, data })}
              onDelete={(id) => deleteAdmissionYearMutation.mutate(id)}
              createFields={[
                { name: 'program_id', label: 'Program *', type: 'select', options: programsData?.items.map((p: { id: string; name: string }) => ({ value: p.id, label: p.name })) || [], required: true },
                { name: 'branch_id', label: 'Branch', type: 'select', options: branchesData?.items.map((b: { id: string; name: string }) => ({ value: b.id, label: b.name })) || [] },
                { name: 'sub_branch_id', label: 'Sub-Branch', type: 'select', options: subBranchesData?.items.map((s: { id: string; name: string }) => ({ value: s.id, label: s.name })) || [] },
                { name: 'year', label: 'Year *', type: 'number', required: true, min: 2000, max: 2100 },
              ]}
            />
          )}

          {activeTab === 'semesters' && (
            <StructureTable
              title="Semesters"
              items={semestersData?.items || []}
              columns={[
                { key: 'number', label: 'Number' },
                { key: 'name', label: 'Name' },
                { key: 'admission_year_id', label: 'Admission Year', render: (v: string) => admissionYearsData?.items.find((a: { id: string; year: number }) => a.id === v)?.year?.toString() || v },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createSemesterMutation.mutate(data)}
              onUpdate={(id, data) => updateSemesterMutation.mutate({ id, data })}
              onDelete={(id) => deleteSemesterMutation.mutate(id)}
              createFields={[
                { name: 'admission_year_id', label: 'Admission Year *', type: 'select', options: admissionYearsData?.items.map((a: { id: string; year: number; program_id: string }) => ({ value: a.id, label: `${a.year} (${a.program_id})` })) || [], required: true },
                { name: 'number', label: 'Number *', type: 'number', required: true, min: 1, max: 20 },
                { name: 'name', label: 'Name', type: 'text' },
              ]}
            />
          )}

          {activeTab === 'sections' && (
            <StructureTable
              title="Sections"
              items={sectionsData?.items || []}
              columns={[
                { key: 'name', label: 'Name' },
                { key: 'semester_id', label: 'Semester', render: (v: string) => semestersData?.items.find((s: { id: string; number: number }) => s.id === v)?.number?.toString() || v },
                { key: 'is_active', label: 'Status', render: (v: boolean) => v ? 'Active' : 'Inactive' },
              ]}
              onCreate={(data) => createSectionMutation.mutate(data)}
              onUpdate={(id, data) => updateSectionMutation.mutate({ id, data })}
              onDelete={(id) => deleteSectionMutation.mutate(id)}
              createFields={[
                { name: 'semester_id', label: 'Semester *', type: 'select', options: semestersData?.items.map((s: { id: string; number: number }) => ({ value: s.id, label: `Semester ${s.number}` })) || [], required: true },
                { name: 'name', label: 'Name *', type: 'text', required: true },
              ]}
            />
          )}

          {activeTab === 'academicGroups' && (
            <div className="space-y-4">
              <AcademicGroupForm
                programs={programsData?.items || []}
                branches={branchesData?.items || []}
                subBranches={subBranchesData?.items || []}
                years={admissionYearsData?.items || []}
                semesters={semestersData?.items || []}
                sections={sectionsData?.items || []}
              />
              <AcademicGroupsView groups={academicGroupsData || []} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

interface StructureTableProps<T> {
  title: string;
  items: T[];
  columns: { key: string; label: string; render?: (value: any) => string }[];
  onCreate: (data: any) => void;
  onUpdate: (id: string, data: any) => void;
  onDelete: (id: string) => void;
  createFields: { name: string; label: string; type: 'text' | 'textarea' | 'number' | 'select' | 'checkbox'; required?: boolean; options?: { value: string; label: string }[]; min?: number; max?: number }[];
}

function StructureTable<T extends { id: string }>({ title, items, columns, onCreate, onUpdate, onDelete, createFields }: StructureTableProps<T>) {
  const [showCreate, setShowCreate] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formData, setFormData] = useState<Record<string, any>>({});

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    onCreate(Object.fromEntries(Object.entries(formData).filter(([, v]) => v !== '')));
    setShowCreate(false);
    setFormData({});
  };

  const handleUpdate = (e: React.FormEvent, id: string) => {
    e.preventDefault();
    onUpdate(id, formData);
    setEditingId(null);
    setFormData({});
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to deactivate this item?')) {
      onDelete(id);
    }
  };

  const startEdit = (item: T) => {
    setEditingId(item.id);
    setFormData({ ...item });
  };

  const getFieldValue = (item: T, key: string) => {
    const keys = key.split('.');
    let value: any = item;
    for (const k of keys) {
      value = value?.[k];
    }
    return value;
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">{title}</h2>
        <button onClick={() => { setShowCreate(true); setFormData({}); }} className="btn-primary text-sm"><Plus className="h-4 w-4 mr-1" /> Add {title.slice(0, -1)}</button>
      </div>

      {/* Table */}
      <div className="table-container">
        <table className="table">
          <thead>
            <tr>
              {columns.map(col => <th key={col.key}>{col.label}</th>)}
              <th className="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 ? (
              <tr><td colSpan={columns.length + 1} className="text-center py-8 text-gray-500">No {title.toLowerCase()} yet</td></tr>
            ) : (
              items.map(item => (
                <tr key={item.id}>
                  {columns.map(col => (
                    <td key={col.key}>{col.render ? col.render(getFieldValue(item, col.key)) : getFieldValue(item, col.key)}</td>
                  ))}
                  <td className="text-right">
                    <div className="flex items-center justify-end gap-2">
                      {editingId === item.id ? (
                        <>
                          <button type="submit" form={`edit-form-${item.id}`} className="btn-primary text-sm">Save</button>
                          <button onClick={() => setEditingId(null)} className="btn-secondary text-sm">Cancel</button>
                        </>
                      ) : (
                        <>
                          <button onClick={() => startEdit(item)} className="btn-ghost p-1" title="Edit"><Edit className="h-4 w-4" /></button>
                          <button onClick={() => handleDelete(item.id)} className="btn-ghost p-1 text-red-600" title="Deactivate"><Trash2 className="h-4 w-4" /></button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Create Form */}
      {showCreate && (
        <div className="card p-4 border border-primary-200 bg-primary-50">
          <h3 className="font-medium mb-3">Create {title.slice(0, -1)}</h3>
          <form onSubmit={handleCreate} className="space-y-3">
            {createFields.map(field => (
              <div key={field.name} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="label">{field.label}</label>
                {field.type === 'select' ? (
                  <select value={formData[field.name] || ''} onChange={e => setFormData({...formData, [field.name]: e.target.value})} className="input" required={field.required}>
                    <option value="">Select...</option>
                    {field.options?.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                  </select>
                ) : field.type === 'checkbox' ? (
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" checked={formData[field.name]} onChange={e => setFormData({...formData, [field.name]: e.target.checked})} className="rounded border-gray-300" />
                    <span>Enabled</span>
                  </label>
                ) : field.type === 'textarea' ? (
                  <textarea value={formData[field.name] || ''} onChange={e => setFormData({...formData, [field.name]: e.target.value})} className="input sm:col-span-2" rows={3} />
                ) : (
                  <input
                    type={field.type === 'number' ? 'number' : 'text'}
                    value={formData[field.name] || ''}
                    onChange={e => setFormData({...formData, [field.name]: e.target.value})}
                    className="input"
                    required={field.required}
                    min={field.min}
                    max={field.max}
                  />
                )}
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
              <button type="button" onClick={() => { setShowCreate(false); setFormData({}); }} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">Create</button>
            </div>
          </form>
        </div>
      )}

      {/* Edit Form */}
      {editingId && items.find(i => i.id === editingId) && (
        <div className="card p-4 border border-yellow-200 bg-yellow-50">
          <h3 className="font-medium mb-3">Edit {title.slice(0, -1)}</h3>
          <form id={`edit-form-${editingId}`} onSubmit={e => handleUpdate(e, editingId!)} className="space-y-3">
            {createFields.map(field => (
              <div key={field.name} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="label">{field.label}</label>
                {field.type === 'select' ? (
                  <select value={formData[field.name] || ''} onChange={e => setFormData({...formData, [field.name]: e.target.value})} className="input" required={field.required}>
                    <option value="">Select...</option>
                    {field.options?.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                  </select>
                ) : field.type === 'checkbox' ? (
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" checked={formData[field.name]} onChange={e => setFormData({...formData, [field.name]: e.target.checked})} className="rounded border-gray-300" />
                    <span>Enabled</span>
                  </label>
                ) : field.type === 'textarea' ? (
                  <textarea value={formData[field.name] || ''} onChange={e => setFormData({...formData, [field.name]: e.target.value})} className="input sm:col-span-2" rows={3} />
                ) : (
                  <input
                    type={field.type === 'number' ? 'number' : 'text'}
                    value={formData[field.name] || ''}
                    onChange={e => setFormData({...formData, [field.name]: e.target.value})}
                    className="input"
                    required={field.required}
                    min={field.min}
                    max={field.max}
                  />
                )}
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3 border-t border-gray-200">
              <button type="button" onClick={() => setEditingId(null)} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

function AcademicGroupsView({ groups }: { groups: AcademicGroupTree[] }) {
  return (
    <div className="space-y-4">
      <div className="table-container">
        <table className="table">
          <thead>
            <tr>
              <th>Program</th>
              <th>Branch</th>
              <th>Sub-Branch</th>
              <th>Year</th>
              <th>Semester</th>
              <th>Section</th>
              <th>Group Name</th>
              <th>Students</th>
              <th>Staff</th>
            </tr>
          </thead>
          <tbody>
            {groups.map(group => (
              <tr key={group.academic_group_id}>
                <td>{group.program_code} - {group.program_name}</td>
                <td>{group.branch_name || '—'}</td>
                <td>{group.sub_branch_name || '—'}</td>
                <td>{group.admission_year}</td>
                <td>Sem {group.semester_number}</td>
                <td>{group.section_name || '—'}</td>
                <td className="font-medium">{group.academic_group_name}</td>
                <td>{group.student_count}</td>
                <td>{group.staff_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
interface Row { id: string; name?: string; year?: number; number?: number; program_id?: string; branch_id?: string | null; admission_year_id?: string; semester_id?: string }

function AcademicGroupForm({ programs, branches, subBranches, years, semesters, sections }: { programs: Row[]; branches: Row[]; subBranches: Row[]; years: Row[]; semesters: Row[]; sections: Row[] }) {
  const empty = { program_id: '', branch_id: '', sub_branch_id: '', admission_year_id: '', semester_id: '', section_id: '', name: '' };
  const [form, setForm] = useState(empty);
  const queryClient = useQueryClient();
  const create = useMutation({
    mutationFn: () => academicGroupsApi.create({
      program_id: form.program_id,
      admission_year_id: form.admission_year_id,
      semester_id: form.semester_id,
      name: form.name,
      branch_id: form.branch_id || undefined,
      sub_branch_id: form.sub_branch_id || undefined,
      section_id: form.section_id || undefined,
    }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['academic-groups-tree'] }); setForm(empty); },
    onError: () => window.alert('Could not create the group. Check that the choices belong together and the group does not already exist.'),
  });

  const select = (key: keyof typeof empty, label: string, rows: Row[], text: (r: Row) => string, required: boolean) => (
    <div>
      <label className="label">{label}{required ? ' *' : ''}</label>
      <select className="input" required={required} value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })}>
        <option value="">Select...</option>
        {rows.map(r => <option key={r.id} value={r.id}>{text(r)}</option>)}
      </select>
    </div>
  );

  return (
    <form className="card p-4 grid grid-cols-1 sm:grid-cols-2 gap-3" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
      <h3 className="font-medium sm:col-span-2">Create Academic Group</h3>
      {select('program_id', 'Program', programs, r => r.name || r.id, true)}
      {select('branch_id', 'Branch', branches.filter(b => b.program_id === form.program_id), r => r.name || r.id, false)}
      {select('sub_branch_id', 'Sub-Branch', subBranches.filter(x => x.branch_id === form.branch_id), r => r.name || r.id, false)}
      {select('admission_year_id', 'Admission Year', years.filter(y => y.program_id === form.program_id), r => String(r.year), true)}
      {select('semester_id', 'Semester', semesters.filter(x => x.admission_year_id === form.admission_year_id), r => `Semester ${r.number}`, true)}
      {select('section_id', 'Section', sections.filter(x => x.semester_id === form.semester_id), r => r.name || r.id, false)}
      <div>
        <label className="label">Group Name *</label>
        <input className="input" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
      </div>
      <div className="sm:col-span-2 flex justify-end">
        <button type="submit" className="btn-primary" disabled={create.isPending}>Create Group</button>
      </div>
    </form>
  );
}
