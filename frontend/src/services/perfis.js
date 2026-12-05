// A API usa o valor em minúsculas; a interface exibe com inicial maiúscula.
export const paraRotulo = (perfil) => (perfil ? perfil[0].toUpperCase() + perfil.slice(1) : null)
export const paraApi = (perfil) => perfil.toLowerCase()
