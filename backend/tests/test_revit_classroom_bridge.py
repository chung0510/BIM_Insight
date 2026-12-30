"""Real HTTP/account/class checks with an isolated MongoDB and a Supabase fixture."""
import copy
from uuid import uuid4

from test_access import access_workspace, actors, headers
from test_classes import add_members, classroom, promote
from test_practice import exercise
from test_revit65 import candidate
from test_revit_routes import ready, upload


def test_class_assignment_can_be_checked_and_submitted_in_revit_without_an_ifc_project(access_workspace, candidate):
    client, db, _ = access_workspace
    cloud = ready(client)
    _, _, teacher, student = actors(client)
    room = add_members(client, teacher, classroom(client, teacher), student)
    legacy = exercise(client, teacher, student, class_id=room['id'], student_ids=[])
    before = copy.deepcopy(db.practice_assignments.find_one({'_id': legacy['id']}))
    listed = client.get('/api/revit/assignments', headers=headers(student)).json()
    assert [a['id'] for a in listed['items']] == [legacy['id']]
    path = '/api/revit/assignments/' + legacy['id']
    task = client.get(path, headers=headers(student))
    assert task.status_code == 200, task.text
    assert task.json()['class_id'] == room['id']
    assert task.json()['origin'] == 'practice'
    assert task.json()['rubric_id'] == client.get('/api/revit/profile', headers=headers(student)).json()['id']
    review = upload(client, student, candidate).json()
    body = {'id': uuid4().hex, 'review_id': review['id']}
    result = client.post(path + '/submissions', headers=headers(student), json=body)
    assert result.status_code == 201, result.text
    assert result.json()['assignment_id'] == legacy['id']
    assert client.post(path + '/submissions', headers=headers(student), json=body).json()['id'] == body['id']
    assert db.revit_submissions.count_documents({}) == 1
    assert db.practice_assignments.find_one({'_id': legacy['id']}) == before
    assert db.projects.count_documents({}) == 0
    assert client.get('/api/revit/submissions/' + body['id'], headers=headers(teacher)).status_code == 200
    assert len(cloud.reviews) == 1
    detail = client.get('/api/practice/classes/' + room['id'], headers=headers(student)).json()
    assert detail['assignment_count'] == 1 and detail['submission_count'] == 1


def test_bridge_preserves_recipients_and_class_ownership(access_workspace):
    client, db, _ = access_workspace
    ready(client)
    admin, user, teacher, student = actors(client)
    newcomer = promote(client, admin, 'late_revit_student', 'student')
    other_teacher = promote(client, admin, 'other_revit_teacher', 'teacher')
    room = add_members(client, teacher, classroom(client, teacher), student)
    task = exercise(client, teacher, student, class_id=room['id'], student_ids=[])
    add_members(client, teacher, room, newcomer)
    path = '/api/revit/assignments/' + task['id']
    for actor in [newcomer, other_teacher]:
        assert client.get(path, headers=headers(actor)).status_code == 404
        assert client.get('/api/revit/assignments', headers=headers(actor)).json()['total'] == 0
    for actor in [admin, user]:
        assert client.get(path, headers=headers(actor)).status_code == 403
    db.practice_class_members.update_one({'class_id': room['id'], 'student_id': student['user']['id']}, {'$set': {'active': False}})
    assert client.get(path, headers=headers(student)).status_code == 404


def test_native_and_legacy_assignments_share_one_paged_class_list(access_workspace):
    client, _, _ = access_workspace
    ready(client)
    _, _, teacher, student = actors(client)
    room = add_members(client, teacher, classroom(client, teacher), student)
    old = exercise(client, teacher, student, class_id=room['id'], student_ids=[])
    new = client.post('/api/revit/assignments', headers=headers(teacher), json={
        'title': 'Revit native class task', 'instructions': 'Check all 65 criteria.', 'class_id': room['id'], 'require_template': False})
    assert new.status_code == 201, new.text
    url = '/api/revit/assignments?class_id=' + room['id'] + '&limit=1'
    first = client.get(url, headers=headers(student)).json()
    second = client.get(url + '&offset=1', headers=headers(student)).json()
    assert first['total'] == second['total'] == 2
    assert {first['items'][0]['id'], second['items'][0]['id']} == {old['id'], new.json()['id']}
    detail = client.get('/api/practice/classes/' + room['id'], headers=headers(student)).json()
    assert detail['assignment_count'] == 2


def test_revit_submissions_are_scoped_and_published_grades_reach_class_counts(access_workspace, candidate):
    client, db, _ = access_workspace
    ready(client)
    _, _, teacher, student = actors(client)
    room = add_members(client, teacher, classroom(client, teacher), student)
    task = exercise(client, teacher, student, class_id=room['id'], student_ids=[])
    review = upload(client, student, candidate).json()
    submission = client.post('/api/revit/assignments/' + task['id'] + '/submissions', headers=headers(student),
                             json={'id': uuid4().hex, 'review_id': review['id']})
    assert submission.status_code == 201, submission.text
    sid = submission.json()['id']
    published = '/api/revit/submissions?published=true&class_id=' + room['id']
    assert client.get(published, headers=headers(student)).json()['total'] == 0
    graded = client.post('/api/revit/submissions/' + sid + '/grade', headers=headers(teacher), json={
        'id': uuid4().hex, 'expected_revision': 0, 'published': True, 'feedback': 'Checked against saved evidence.',
        'manual_scores': [], 'automatic_overrides': []})
    assert graded.status_code == 200, graded.text
    assert client.get(published, headers=headers(student)).json()['items'][0]['id'] == sid
    detail = client.get('/api/practice/classes/' + room['id'], headers=headers(student)).json()
    assert detail['published_count'] == 1 and detail['pending_count'] == 0
    assert client.get('/api/practice/summary', headers=headers(student)).json()['published'] == 1
    notices=client.get('/api/practice/notifications',headers=headers(student)).json()['items']
    assert any(n['kind']=='revit_grade_published' and n['assignment_id']==task['id'] for n in notices)
    db.revit_submissions.update_one({'_id':sid},{'$unset':{'grade_published':''}})
    assert client.get(published,headers=headers(student)).json()['items'][0]['id']==sid
    other = classroom(client, teacher, 'OTHER-REVIT')
    assert client.get('/api/revit/submissions?class_id=' + other['id'], headers=headers(student)).status_code == 404
