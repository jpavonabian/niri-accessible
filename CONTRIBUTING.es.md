# Cómo contribuir

*[Read in English](CONTRIBUTING.md)*

Las contribuciones son bienvenidas: incidencias, arreglos, traducciones y
pull requests.

## Certificado de origen del desarrollador (DCO)

Cada commit de una pull request tiene que ir firmado (sign-off), certificando
el [Developer Certificate of Origin](DCO): que el cambio es tuyo o que tienes
derecho a aportarlo con la licencia del proyecto (GPL-3.0). No es una cesión
de derechos de autor: la autoría de tu trabajo sigue siendo tuya. El texto
que vale es el original en inglés, en el archivo [DCO](DCO).

Firmar es añadir esta línea al final del mensaje del commit, con tu nombre
real y el correo de tus commits:

```
Signed-off-by: Tu Nombre <tu@ejemplo.org>
```

Git la añade solo con `-s`:

```bash
git commit -s
```

Si se te olvidó, firma el último commit con `git commit --amend -s`, o todos
los de tu rama con `git rebase --signoff main`, y vuelve a subirlos con
`git push --force-with-lease`.

Una comprobación automática en cada pull request revisa que todos sus commits
estén firmados.
