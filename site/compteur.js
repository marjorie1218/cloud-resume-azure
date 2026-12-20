const API = "https://func-cv-mc2611.azurewebsites.net/api/visites";

async function afficherVisites() {
    // 1. retrouver l'emplacement du nombre
    const zone = document.getElementById("visites");

    try {
        // 2. appeler l'API en POST et attendre la réponse
        const reponse = await fetch(API, { method: "POST" });

        // si le serveur a répondu par une erreur (500, 404…), on passe au catch
        if (!reponse.ok) {
            throw new Error("Réponse de l'API : " + reponse.status);
        }

        // 3. lire le JSON de la réponse
        const donnees = await reponse.json();

        // 4. écrire le nombre dans l'emplacement
        zone.textContent = donnees.visites;

    } catch (erreur) {
        // 5. afficher un tiret et noter l'erreur dans la console
        zone.textContent = "—";
        console.error("Compteur indisponible :", erreur);
    }
}

afficherVisites();