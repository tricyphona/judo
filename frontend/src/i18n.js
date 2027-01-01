import { ref } from 'vue'

export const STORAGE_KEY = 'judo_locale'
export const SUPPORTED_LOCALES = ['nl', 'en']

export const translations = {
  nl: {
    'app.title': 'Tatami-schema',
    'app.subtitle': 'Judotoernooi — vind je mat en starttijd',
    'app.pageTitle': 'Judotoernooi — Jouw mat',
    'app.language': 'Taal',
    'nav.backPlayers': 'Terug naar spelerspagina',
    'nav.backManager': 'Terug naar manager',
    'nav.backAdmin': 'Terug naar beheerder',
    'nav.backUsers': 'Terug naar gebruikers',
    'nav.logout': 'Uitloggen',
    'mat.number': 'Mat {number}',
    'mat.unknown': 'Mat nog niet bekend',
    'mat.finalPending': 'De definitieve mat wordt nog bepaald.',
    'mat.schedulePending': 'Het schema wordt nog gemaakt. De definitieve matten volgen later.',
    'mat.somePending': 'Voor sommige wedstrijden is de definitieve mat nog niet bekend.',
    'map.label': 'Plattegrond van de zaal met matten 1 tot en met 9',
    'map.warmup': 'Warming-up',
    'map.podium': 'Podium',
    'map.entrance': 'Ingang',
    'common.username': 'Gebruikersnaam',
    'common.password': 'Wachtwoord',
    'common.passwordMin': 'Wachtwoord (minimaal 8 tekens)',
    'common.login': 'Inloggen',
    'common.loggingIn': 'Bezig met inloggen…',
    'common.loginFirst': 'Log eerst in als {role}.',
    'common.genericError': 'Er ging iets mis. Probeer het over een minuut opnieuw.',
    'common.sessionExpired': 'Sessie verlopen. Log opnieuw in.',
    'common.wrongCredentials': 'Onjuiste gebruikersnaam of wachtwoord.',
    'common.saving': 'Bezig met opslaan…',
    'common.cancel': 'Annuleren',
    'common.changePassword': 'Wachtwoord wijzigen',
    'common.hideMap': 'Kaart verbergen',
    'common.showMap': 'Kaart tonen',
    'common.showPassed': 'Toon gespeelde wedstrijden',
    'common.hidePassed': 'Verberg gespeelde wedstrijden',
    'common.mat': 'Mat',
    'common.time': 'Tijd',
    'common.roleAdmin': 'beheerder',
    'common.roleManager': 'teammanager',
    'player.yourName': 'Je naam',
    'player.namePlaceholder': 'bijv. Anna de Vries',
    'player.lookingUp': 'Je naam wordt opgezocht…',
    'player.findMatches': 'Zoek mijn wedstrijden',
    'player.notFoundRefresh': 'Speler "{name}" niet gevonden. Controleer de spelling of zoek opnieuw.',
    'player.notFound': 'Speler "{name}" niet gevonden. Controleer de spelling.',
    'player.tooManyPolling': 'Te veel verzoeken — automatisch verversen gepauzeerd. Ververs de pagina om opnieuw te proberen.',
    'player.tooMany': 'Te veel verzoeken. Wacht even en probeer het opnieuw.',
    'player.hi': 'Hoi',
    'player.expectedAt': 'Je wordt verwacht op',
    'player.matNumber': 'mat {number}',
    'player.at': 'om',
    'player.poule': 'Poule',
    'player.allPassed': 'Al je wedstrijden zijn voorbij. Goed gedaan vandaag!',
    'player.noMatches': 'Er zijn nog geen wedstrijden voor je gepland.',
    'player.yourMatches': 'Jouw wedstrijden',
    'manager.loginTitle': 'Inloggen als teammanager',
    'manager.yourPlayers': 'Jouw spelers',
    'manager.highlightMyMats': 'Markeer mijn matten',
    'manager.highlightTitle': 'Markeer de matten waar je spelers worden verwacht',
    'manager.resetHighlight': 'Markering herstellen',
    'manager.resetHighlightTitle': 'Herstel de standaardmarkering',
    'manager.mapClickHint': 'Klik op een mat om de markering aan of uit te zetten.',
    'manager.searchPlaceholder': 'Zoek speler…',
    'manager.sortFilter': 'Sorteer en filter',
    'manager.allMats': 'Alle matten',
    'manager.noPlayers': 'Geen spelers gevonden.',
    'admin.loginTitle': 'Inloggen als beheerder',
    'admin.uploadTitle': 'Schema uploaden',
    'admin.uploadInstructions': 'Excel met kolommen A starttijd, B vereniging, D klasse-poule, F voornaam, G achternaam, H mat.',
    'admin.uploading': 'Uploaden…',
    'admin.uploadExcel': 'Excel uploaden',
    'admin.uploadFailed': 'Uploaden mislukt. Controleer het bestand en probeer het opnieuw.',
    'admin.uploadedPlayers': {
      one: '{count} speler geüpload.',
      other: '{count} spelers geüpload.',
    },
    'admin.manageUsers': 'Gebruikers beheren',
    'password.current': 'Huidig wachtwoord',
    'password.newMin': 'Nieuw wachtwoord (minimaal 8 tekens)',
    'password.repeat': 'Herhaal nieuw wachtwoord',
    'password.mismatch': 'De nieuwe wachtwoorden komen niet overeen.',
    'password.failed': 'Wachtwoord wijzigen mislukt.',
    'password.changed': 'Wachtwoord gewijzigd. Log opnieuw in met je nieuwe wachtwoord.',
    'users.title': 'Gebruikersbeheer',
    'users.existing': 'Bestaande gebruikers',
    'users.createUser': 'Gebruiker aanmaken',
    'users.cancelDelete': 'Verwijderen annuleren',
    'users.deleteUsers': 'Gebruikers verwijderen…',
    'users.ownAccountDelete': 'Je kunt je eigen account niet verwijderen',
    'users.resetPassword': 'Wachtwoord resetten',
    'users.newPasswordFor': 'Nieuw wachtwoord voor {target} (minimaal 8 tekens)',
    'users.setNewPassword': 'Nieuw wachtwoord instellen',
    'users.deleteSelected': 'Geselecteerde verwijderen ({count})',
    'users.confirmDelete': {
      one: 'Weet je zeker dat je 1 account wilt verwijderen? Dit kan niet ongedaan worden gemaakt.',
      other: 'Weet je zeker dat je {count} accounts wilt verwijderen? Dit kan niet ongedaan worden gemaakt.',
    },
    'users.resetFailed': 'Wachtwoord resetten mislukt.',
    'users.resetSuccess': 'Wachtwoord gereset voor {target}. Bestaande sessies zijn nu ongeldig.',
    'users.deleteFailed': 'Gebruikers verwijderen mislukt.',
    'users.deleted': {
      one: 'Aantal verwijderde accounts: {count}.',
      other: 'Aantal verwijderde accounts: {count}.',
    },
    'createUser.usernamePlaceholder': 'bijv. manager1',
    'createUser.role': 'Rol',
    'createUser.roleManager': 'Teammanager',
    'createUser.roleAdmin': 'Beheerder',
    'createUser.clubOptional': 'Club (voor teammanagers, optioneel)',
    'createUser.clubSearch': 'Typ om clubs te zoeken…',
    'createUser.clubHelp': 'Suggesties komen uit de geüploade Excel (kolom B). Vrije tekst is ook toegestaan.',
    'createUser.noClubs': 'Nog geen clubs in het geüploade schema.',
    'createUser.clubsUnavailable': 'Clubsuggesties niet beschikbaar — typ de clubnaam handmatig in.',
    'createUser.creating': 'Aanmaken…',
    'createUser.created': '{username} aangemaakt.',
    'createUser.failed': 'Gebruiker aanmaken mislukt.',
    'api.forbidden': 'Verboden',
    'api.tooManyAttempts': 'Te veel pogingen. Probeer het over een paar minuten opnieuw.',
    'api.tooManyRequests': 'Te veel verzoeken. Wacht even en probeer het opnieuw.',
    'api.loginRequired': 'Inloggen vereist',
    'api.adminRoleRequired': 'Beheerdersrol vereist',
    'api.managerRoleRequired': 'Teammanagerrol vereist',
    'api.sessionExpired': 'Sessie verlopen',
    'api.wrongCredentials': 'Onjuiste gebruikersnaam of wachtwoord',
    'api.currentPasswordWrong': 'Huidig wachtwoord is onjuist',
    'api.newPasswordMin': 'Nieuw wachtwoord moet minimaal 8 tekens bevatten',
    'api.usernameRequired': 'Gebruikersnaam is verplicht',
    'api.roleInvalid': "Rol moet 'admin' of 'manager' zijn",
    'api.passwordMin': 'Wachtwoord moet minimaal 8 tekens bevatten',
    'api.usernameExists': 'Gebruikersnaam bestaat al',
    'api.noUsersSelected': 'Geen gebruikers geselecteerd',
    'api.useChangePassword': 'Gebruik wachtwoord wijzigen voor je eigen account',
    'api.userNotFound': 'Gebruiker niet gevonden',
    'api.playerNotFound': 'Speler niet gevonden',
    'api.uploadFileType': 'Upload een .xls- of .xlsx-bestand',
    'api.uploadReadFailed': 'Kan Excel-bestand niet lezen',
    'api.uploadEmpty': 'Excel-bestand is leeg',
    'api.uploadNoPlayers': 'Geen spelersregels gevonden in het blad',
    'api.uploadBadRow': 'Fout in rij {row}: {error}',
    'api.invalidTime': 'ongeldige tijd: {value}',
    'api.invalidMat': 'ongeldige mat: {value}',
  },
  en: {
    'app.title': 'Tatami Schedule',
    'app.subtitle': 'Judo tournament — find your mat and start time',
    'app.pageTitle': 'Judo Tournament — Your Mat',
    'app.language': 'Language',
    'nav.backPlayers': 'Back to player page',
    'nav.backManager': 'Back to manager',
    'nav.backAdmin': 'Back to admin',
    'nav.backUsers': 'Back to users',
    'nav.logout': 'Log out',
    'mat.number': 'Mat {number}',
    'mat.unknown': 'Mat TBD',
    'mat.finalPending': 'The final mat is still being determined.',
    'mat.schedulePending': 'The schedule is still being created. The final mats will follow later.',
    'mat.somePending': 'The final mat is not yet known for some matches.',
    'map.label': 'Venue floor plan with mats 1 to 9',
    'map.warmup': 'Warm-up',
    'map.podium': 'Podium',
    'map.entrance': 'Entrance',
    'common.username': 'Username',
    'common.password': 'Password',
    'common.passwordMin': 'Password (min. 8 characters)',
    'common.login': 'Log in',
    'common.loggingIn': 'Logging in…',
    'common.loginFirst': 'Please log in as {role} first.',
    'common.genericError': 'Something went wrong. Please try again in a minute.',
    'common.sessionExpired': 'Session expired. Please log in again.',
    'common.wrongCredentials': 'Wrong username or password.',
    'common.saving': 'Saving…',
    'common.cancel': 'Cancel',
    'common.changePassword': 'Change password',
    'common.hideMap': 'Hide map',
    'common.showMap': 'Show map',
    'common.showPassed': 'Show played matches',
    'common.hidePassed': 'Hide played matches',
    'common.mat': 'Mat',
    'common.time': 'Time',
    'common.roleAdmin': 'admin',
    'common.roleManager': 'manager',
    'player.yourName': 'Your name',
    'player.namePlaceholder': 'e.g. Anna de Vries',
    'player.lookingUp': 'Looking you up…',
    'player.findMatches': 'Find my matches',
    'player.notFoundRefresh': 'No player found named "{name}". Check the spelling or look up again.',
    'player.notFound': 'No player found named "{name}". Check the spelling.',
    'player.tooManyPolling': 'Too many requests — polling paused. Reload to retry.',
    'player.tooMany': 'Too many requests. Please wait a moment and try again.',
    'player.hi': 'Hi',
    'player.expectedAt': 'You are expected at',
    'player.matNumber': 'mat {number}',
    'player.at': 'at',
    'player.poule': 'Pool',
    'player.allPassed': 'All your matches have passed. Good job today!',
    'player.noMatches': 'No matches scheduled for you yet.',
    'player.yourMatches': 'Your matches',
    'manager.loginTitle': 'Team manager login',
    'manager.yourPlayers': 'Your players',
    'manager.highlightMyMats': 'Highlight my mats',
    'manager.highlightTitle': 'Highlight the mats where your players are expected',
    'manager.resetHighlight': 'Reset highlight',
    'manager.resetHighlightTitle': 'Restore the default highlight',
    'manager.mapClickHint': 'Click a mat to toggle its highlight.',
    'manager.searchPlaceholder': 'Search player…',
    'manager.sortFilter': 'Sort & filter',
    'manager.allMats': 'All mats',
    'manager.noPlayers': 'No players found.',
    'admin.loginTitle': 'Admin login',
    'admin.uploadTitle': 'Upload schedule',
    'admin.uploadInstructions': 'Excel with columns A start time, B club, D class-poule, F first name, G last name, H mat.',
    'admin.uploading': 'Uploading…',
    'admin.uploadExcel': 'Upload Excel',
    'admin.uploadFailed': 'Upload failed. Check the file and try again.',
    'admin.uploadedPlayers': {
      one: 'Uploaded {count} player.',
      other: 'Uploaded {count} players.',
    },
    'admin.manageUsers': 'Manage users',
    'password.current': 'Current password',
    'password.newMin': 'New password (min. 8 characters)',
    'password.repeat': 'Repeat new password',
    'password.mismatch': "New passwords don't match.",
    'password.failed': 'Could not change password.',
    'password.changed': 'Password updated. Please log in again with your new password.',
    'users.title': 'User administration',
    'users.existing': 'Existing users',
    'users.createUser': 'Create user',
    'users.cancelDelete': 'Cancel delete',
    'users.deleteUsers': 'Delete users…',
    'users.ownAccountDelete': 'You cannot delete your own account',
    'users.resetPassword': 'Reset password',
    'users.newPasswordFor': 'New password for {target} (min. 8 characters)',
    'users.setNewPassword': 'Set new password',
    'users.deleteSelected': 'Delete selected ({count})',
    'users.confirmDelete': {
      one: 'Delete 1 account? This cannot be undone.',
      other: 'Delete {count} accounts? This cannot be undone.',
    },
    'users.resetFailed': 'Could not reset password.',
    'users.resetSuccess': 'Password reset for {target}. Their existing sessions are now invalid.',
    'users.deleteFailed': 'Could not delete users.',
    'users.deleted': {
      one: 'Deleted {count} account.',
      other: 'Deleted {count} accounts.',
    },
    'createUser.usernamePlaceholder': 'e.g. manager1',
    'createUser.role': 'Role',
    'createUser.roleManager': 'Manager',
    'createUser.roleAdmin': 'Admin',
    'createUser.clubOptional': 'Club (for managers, optional)',
    'createUser.clubSearch': 'Type to search clubs…',
    'createUser.clubHelp': 'Suggestions come from the uploaded Excel (column B). Free text is also allowed.',
    'createUser.noClubs': 'No clubs in the uploaded sheet yet.',
    'createUser.clubsUnavailable': 'Club suggestions unavailable — type the club name manually.',
    'createUser.creating': 'Creating…',
    'createUser.created': 'Created {username}.',
    'createUser.failed': 'Could not create user.',
    'api.forbidden': 'Forbidden',
    'api.tooManyAttempts': 'Too many attempts. Try again in a few minutes.',
    'api.tooManyRequests': 'Too many requests. Please wait a moment.',
    'api.loginRequired': 'Login required',
    'api.adminRoleRequired': 'Admin role required',
    'api.managerRoleRequired': 'Manager role required',
    'api.sessionExpired': 'Session expired',
    'api.wrongCredentials': 'Wrong username or password',
    'api.currentPasswordWrong': 'Current password is wrong',
    'api.newPasswordMin': 'New password must be at least 8 characters',
    'api.usernameRequired': 'Username is required',
    'api.roleInvalid': "Role must be 'admin' or 'manager'",
    'api.passwordMin': 'Password must be at least 8 characters',
    'api.usernameExists': 'Username already exists',
    'api.noUsersSelected': 'No users selected',
    'api.useChangePassword': 'Use change password for your own account',
    'api.userNotFound': 'User not found',
    'api.playerNotFound': 'Player not found',
    'api.uploadFileType': 'Upload an .xls or .xlsx file',
    'api.uploadReadFailed': 'Could not read Excel file',
    'api.uploadEmpty': 'Excel file is empty',
    'api.uploadNoPlayers': 'No player rows found in sheet',
    'api.uploadBadRow': 'Bad row {row}: {error}',
    'api.invalidTime': 'Invalid time: {value}',
    'api.invalidMat': 'Invalid mat: {value}',
  },
}

// Raw messages from older frontends and the API are resolved to stable keys.
const MESSAGE_KEYS = new Map([
  ['De definitieve mat wordt nog bepaald.', 'mat.finalPending'],
  ['The final mat is still being determined.', 'mat.finalPending'],
  ['Het schema wordt nog gemaakt. De definitieve matten volgen later.', 'mat.schedulePending'],
  ['The schedule is still being created. The final mats will follow later.', 'mat.schedulePending'],
  ['Voor sommige wedstrijden is de definitieve mat nog niet bekend.', 'mat.somePending'],
  ['The final mat is not yet known for some matches.', 'mat.somePending'],
  ['Mat nog niet bekend', 'mat.unknown'],
  ['Mat TBD', 'mat.unknown'],
  ['Sessie verlopen. Log opnieuw in.', 'common.sessionExpired'],
  ['Session expired. Please log in again.', 'common.sessionExpired'],
  ['Er ging iets mis. Probeer het over een minuut opnieuw.', 'common.genericError'],
  ['Something went wrong. Please try again in a minute.', 'common.genericError'],
  ['Wachtwoord gewijzigd. Log opnieuw in met je nieuwe wachtwoord.', 'password.changed'],
  ['Password updated. Please log in again with your new password.', 'password.changed'],
  ['Verboden', 'api.forbidden'],
  ['Forbidden', 'api.forbidden'],
  ['Te veel pogingen. Probeer het over een paar minuten opnieuw.', 'api.tooManyAttempts'],
  ['Too many attempts. Try again in a few minutes.', 'api.tooManyAttempts'],
  ['Te veel verzoeken. Wacht even en probeer het opnieuw.', 'api.tooManyRequests'],
  ['Too many requests. Please wait a moment.', 'api.tooManyRequests'],
  ['Inloggen vereist', 'api.loginRequired'],
  ['Login required', 'api.loginRequired'],
  ['Beheerdersrol vereist', 'api.adminRoleRequired'],
  ['Admin role required', 'api.adminRoleRequired'],
  ['Teammanagerrol vereist', 'api.managerRoleRequired'],
  ['Manager role required', 'api.managerRoleRequired'],
  ['Sessie verlopen', 'api.sessionExpired'],
  ['Session expired', 'api.sessionExpired'],
  ['Onjuiste gebruikersnaam of wachtwoord', 'api.wrongCredentials'],
  ['Wrong username or password', 'api.wrongCredentials'],
  ['Huidig wachtwoord is onjuist', 'api.currentPasswordWrong'],
  ['Current password is wrong', 'api.currentPasswordWrong'],
  ['Nieuw wachtwoord moet minimaal 8 tekens bevatten', 'api.newPasswordMin'],
  ['New password must be at least 8 characters', 'api.newPasswordMin'],
  ['Gebruikersnaam is verplicht', 'api.usernameRequired'],
  ['Username is required', 'api.usernameRequired'],
  ["Rol moet 'admin' of 'manager' zijn", 'api.roleInvalid'],
  ["Role must be 'admin' or 'manager'", 'api.roleInvalid'],
  ['Wachtwoord moet minimaal 8 tekens bevatten', 'api.passwordMin'],
  ['Password must be at least 8 characters', 'api.passwordMin'],
  ['Gebruikersnaam bestaat al', 'api.usernameExists'],
  ['Username already exists', 'api.usernameExists'],
  ['Geen gebruikers geselecteerd', 'api.noUsersSelected'],
  ['No users selected', 'api.noUsersSelected'],
  ['Je kunt je eigen account niet verwijderen', 'users.ownAccountDelete'],
  ['You cannot delete your own account', 'users.ownAccountDelete'],
  ['Gebruik wachtwoord wijzigen voor je eigen account', 'api.useChangePassword'],
  ['Use change password for your own account', 'api.useChangePassword'],
  ['Gebruiker niet gevonden', 'api.userNotFound'],
  ['User not found', 'api.userNotFound'],
  ['Speler niet gevonden', 'api.playerNotFound'],
  ['Player not found', 'api.playerNotFound'],
  ['Upload een .xls- of .xlsx-bestand', 'api.uploadFileType'],
  ['Upload an .xls or .xlsx file', 'api.uploadFileType'],
  ['Kan Excel-bestand niet lezen', 'api.uploadReadFailed'],
  ['Could not read Excel file', 'api.uploadReadFailed'],
  ['Excel-bestand is leeg', 'api.uploadEmpty'],
  ['Excel file is empty', 'api.uploadEmpty'],
  ['Geen spelersregels gevonden in het blad', 'api.uploadNoPlayers'],
  ['No player rows found in sheet', 'api.uploadNoPlayers'],
])

function normalizeLocale(value) {
  return SUPPORTED_LOCALES.includes(value) ? value : null
}

export function detectLocale(storage) {
  try {
    return normalizeLocale(storage?.getItem(STORAGE_KEY)) || 'nl'
  } catch {
    return 'nl'
  }
}

const defaultStorage = (() => {
  try {
    return globalThis.localStorage || null
  } catch {
    return null
  }
})()

export const locale = ref(detectLocale(defaultStorage))

function interpolate(template, params) {
  return template.replace(/\{([A-Za-z][A-Za-z0-9_]*)\}/g, (placeholder, name) => {
    if (!Object.prototype.hasOwnProperty.call(params, name)) return placeholder
    const value = params[name]
    return value && typeof value === 'object' ? messageText(value) : String(value ?? '')
  })
}

function translationEntry(table, key) {
  return Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined
}

export function t(key, params = {}) {
  const normalizedKey = MESSAGE_KEYS.get(key) || key
  const table = translations[locale.value] || translations.nl
  const entry = translationEntry(table, normalizedKey) ?? translationEntry(translations.nl, normalizedKey)
  if (entry === undefined) return key
  const template = entry && typeof entry === 'object'
    ? entry[Number(params.count) === 1 ? 'one' : 'other'] || entry.other
    : entry
  return interpolate(template, params)
}

export function setLocale(value, storage = defaultStorage) {
  const normalized = normalizeLocale(value)
  if (!normalized) return
  locale.value = normalized
  try {
    storage?.setItem(STORAGE_KEY, normalized)
  } catch {
    // The selected language still works when storage is unavailable.
  }
  if (typeof document !== 'undefined') {
    document.documentElement.lang = normalized
    document.title = t('app.pageTitle')
  }
}

export function message(key, params = {}) {
  return { key, params }
}

export function messageText(value) {
  if (!value) return ''
  if (typeof value === 'object') {
    if (value.key) return t(value.key, value.params)
    return value.text || ''
  }
  return t(value)
}

export function apiMessage(detail, fallbackKey = 'common.genericError') {
  if (typeof detail !== 'string' || !detail) return message(fallbackKey)
  const key = MESSAGE_KEYS.get(detail)
  if (key) return message(key)

  let match = detail.match(/^(?:Fout in rij|Bad row) (\d+): (.*)$/)
  if (match) {
    return message('api.uploadBadRow', {
      row: match[1],
      error: apiMessage(match[2]),
    })
  }
  match = detail.match(/^(?:ongeldige tijd|cannot parse time): (.*)$/)
  if (match) return message('api.invalidTime', { value: match[1] })
  match = detail.match(/^(?:ongeldige mat|cannot parse mat): (.*)$/)
  if (match) return message('api.invalidMat', { value: match[1] })

  // Unknown strings remain visible; structured validation errors use the fallback.
  return { text: detail }
}

if (typeof document !== 'undefined') {
  document.documentElement.lang = locale.value
  document.title = t('app.pageTitle')
}
