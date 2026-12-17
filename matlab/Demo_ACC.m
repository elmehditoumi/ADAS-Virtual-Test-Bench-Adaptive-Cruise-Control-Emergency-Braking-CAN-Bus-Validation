% M2 Mecatronique - Simulation ACC longitudinale sans toolbox
% Modifier Th puis relancer pour comparer les intervalles de suivi.
Th = 2;                 % secondes : essayer 1.5, 2 ou 2.5
dt = 0.05; t = 0:dt:45;
Vcons = 90/3.6;         % m/s
% Le vehicule de tete ralentit puis reprend sa vitesse initiale.
u = interp1([0 5 10 25 30 45],[90 90 54 54 90 90],t)/3.6;
v = zeros(size(t)); d = v; a = v;
v(1) = Vcons;
d(1) = 5 + Th*v(1);    % depart a l'equilibre
for k = 1:numel(t)-1
    cible = 5 + Th*v(k);
    % Deux commandes en m/s^2. La plus restrictive est retenue.
    a_vitesse = 0.8*(Vcons-v(k));
    a_suivi = 0.35*(d(k)-cible) + 0.85*(u(k)-v(k));
    a(k) = max(-3,min([2 a_vitesse a_suivi]));
    v(k+1) = v(k) + dt*a(k);
    % Integration trapezoidale de la vitesse relative
    d(k+1) = d(k) + dt/2*(u(k)+u(k+1)-v(k)-v(k+1));
end
Dref = 5 + Th*v;
assert(all(isfinite(d)) && all(d>0),'Verifier les distances simulees');
fprintf('Distance minimale = %.2f m, vitesse finale = %.2f km/h\n',min(d),3.6*v(end));
figure('Name','ACC - Simulation longitudinale','Color','w','Position',[60 60 950 650]);
subplot(3,1,1)
plot(t,3.6*v,'b',t,3.6*u,'r--','LineWidth',1.8); grid on
ylabel('Vitesse (km/h)'); legend('ACC','Vehicule de tete','Location','best');
title(sprintf('Regulation adaptative | Intervalle %.1f s',Th))
subplot(3,1,2)
plot(t,d,'b',t,Dref,'r--','LineWidth',1.8); grid on
ylabel('Distance (m)'); legend('Simulee','Cible','Location','best')
subplot(3,1,3)
stairs(t(1:end-1),a(1:end-1),'Color',[0 0.48 0.38],'LineWidth',1.6);
grid on; ylabel('Acceleration (m/s^2)'); xlabel('Temps (s)')
% Hypotheses : mesures ideales, acceleration appliquee sans retard.
% Pas de simulation CAN, FCW ou AEB. Modele pedagogique uniquement.
