'use strict';
const KEY = 'home-library.v1';
const $ = selector => document.querySelector(selector);
const form = $('form');
const editor = $('#editor');
const deletion = $('#deletion');
const query = $('#query');
const fields = { title: 150, author: 100, genre: 60 };
let books = [];
let snapshot = null;
let selected = null;

function validate(book) {
  for (const [field, max] of Object.entries(fields)) {
    const value = book[field];
    if (typeof value !== 'string' || !value.trim() || value.length > max ||
        value !== value.trim() || /[\r\n]/.test(value)) {
      return [field, 'Введите текст длиной от 1 до ' + max + ' знаков.'];
    }
  }
  const last = new Date().getFullYear();
  if (!Number.isInteger(book.year) || book.year < 1 || book.year > last) {
    return ['year', 'Укажите целый год от 1 до ' + last + '.'];
  }
}

function load() {
  try {
    snapshot = localStorage.getItem(KEY);
    const data = snapshot === null ? [] : JSON.parse(snapshot);
    const ids = new Set();
    if (!Array.isArray(data)) throw Error();
    for (const item of data) {
      if (!item || !/^[0-9a-f]{32}$/.test(String(item.id)) ||
          typeof item.id !== 'string' || ids.has(item.id) || validate(item)) throw Error();
      ids.add(item.id);
    }
    books = data;
    render();
  } catch {
    $('#issue').textContent = 'Не удалось прочитать каталог. Проверьте доступ к хранилищу и формат данных. Запись заблокирована.';
    $('#add').disabled = query.disabled = true;
  }
}

function newId() {
  let id;
  do {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    id = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
  } while (books.some(book => book.id === id));
  return id;
}

function commit(next, dialog) {
  const error = dialog.querySelector('.error');
  try {
    if (localStorage.getItem(KEY) !== snapshot) {
      error.textContent = 'Каталог изменён в другой вкладке. Обновите страницу.';
      return;
    }
    const raw = JSON.stringify(next);
    localStorage.setItem(KEY, raw);
    snapshot = raw;
  } catch {
    error.textContent = 'Запись не выполнена. Проверьте разрешения и свободное место.';
    return;
  }
  books = next;
  dialog.close();
  query.value = '';
  render();
}

function render() {
  const term = query.value.trim().toLowerCase();
  const matches = books.filter(b => b.title.toLowerCase().includes(term) ||
                                    b.author.toLowerCase().includes(term));
  $('#count').textContent = term ? 'Найдено ' + matches.length + ' из ' + books.length :
                                    'Всего книг в каталоге — ' + books.length;
  $('#clear').hidden = !query.value;
  $('#empty').hidden = matches.length > 0;
  $('#empty h2').textContent = term ? 'Ничего не найдено' : 'Пока нет книг';
  $('#empty p').textContent = term ? 'Измените запрос или сбросьте поиск.' :
    'Нажмите «Добавить книгу», чтобы создать первую запись.';
  $('#catalog').replaceChildren();
  for (const book of matches) {
    const row = $('#card').content.cloneNode(true);
    row.querySelector('.cover').textContent = Array.from(book.title)[0].toUpperCase();
    row.querySelector('h2').textContent = book.title;
    row.querySelector('p').textContent = book.author;
    row.querySelector('small').textContent = book.genre + ' · ' + book.year;
    row.querySelector('.edit').onclick = () => openEditor(book);
    row.querySelector('.remove').onclick = () => {
      selected = book.id;
      $('#target').textContent = '«' + book.title + '» — ' + book.author + ', ' + book.year;
      $('#deletion .error').textContent = '';
      deletion.showModal();
    };
    $('#catalog').append(row);
  }
}

function openEditor(book) {
  selected = book?.id ?? null;
  $('#heading').textContent = book ? 'Изменить книгу' : 'Добавить книгу';
  $('#editor .error').textContent = '';
  for (const input of form.querySelectorAll('input')) input.value = book?.[input.name] ?? '';
  editor.showModal();
}

function saveBook(event) {
  event.preventDefault();
  const book = Object.fromEntries(new FormData(form));
  for (const key of Object.keys(book)) book[key] = book[key].trim();
  book.year = /^[0-9]{1,4}$/.test(book.year) ? Number(book.year) : NaN;
  const problem = validate(book);
  if (problem) {
    $('#editor .error').textContent = problem[1];
    form.elements[problem[0]].focus();
    return;
  }
  book.id = selected ?? newId();
  commit(selected ? books.map(b => b.id === selected ? book : b) : [book, ...books], editor);
}

$('#add').onclick = () => openEditor();
form.onsubmit = saveBook;
$('#confirm').onclick = () => commit(books.filter(b => b.id !== selected), deletion);
for (const button of document.querySelectorAll('.cancel')) {
  button.onclick = () => button.closest('dialog').close();
}
query.oninput = render;
$('#clear').onclick = () => { query.value = ''; render(); query.focus(); };
load();
