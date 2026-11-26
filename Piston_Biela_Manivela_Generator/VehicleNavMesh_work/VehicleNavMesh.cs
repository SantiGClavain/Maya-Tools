using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;
using Unity.AI.Navigation;

#if UNITY_EDITOR
using UnityEditor;
#endif

/// <summary>Vehiculo cinematico sobre pavimento plano. Las distancias se expresan en metros.</summary>
[DisallowMultipleComponent]
public class VehicleNavMesh : MonoBehaviour
{
    [Header("Control")]
    [Tooltip("Activar inicia un intento. Llegada, fallo o desactivacion detienen el agente.")]
    public bool isEngineOn;
    [Tooltip("Solicitud externa de frenado. Mantener true mantiene el vehiculo frenado; false permite continuar.")]
    public bool autoBrake;
    public Transform vechicleDestiny;
    [Tooltip("Usa la posicion del destino proyectada sobre el plano del suelo del vehiculo. Permite marcadores elevados.")]
    public bool projectDestinationToGround = true;
    [Min(0.01f), Tooltip("Margen para encontrar NavMesh alrededor del destino proyectado (m). Independiente de la tolerancia de llegada.")]
    public float destinationSampleDistance = 0.3f;

    [Header("Modelo y navegacion")]
    [Tooltip("Raiz movil, situada en el plano del suelo. Su eje Y local es la normal del pavimento.")]
    public Transform vehicleParent;
    [Tooltip("Direccion local de avance. Se proyecta sobre el plano XZ del vehicleParent.")]
    public Vector3 forwardDirection = Vector3.forward;
    [Tooltip("Superficie horneada. Usa su Agent Type; para aislarla de otras superficies usa un Agent Type exclusivo.")]
    public NavMeshSurface vehicleNavMeshSurface;
    [Min(0.01f), Tooltip("Desfase vertical permitido entre el suelo visual y el NavMesh horneado (m). No desplaza el modelo ni permite saltar huecos horizontales.")]
    public float navMeshHeightTolerance = 0.25f;
    [Tooltip("Debe estar en vehicleParent. Se crea automaticamente si falta.")]
    public NavMeshAgent vehicleNavMeshAgent;
    [Tooltip("Caja que cubre la carroceria. Debe pertenecer a la raiz movil o a uno de sus hijos.")]
    public BoxCollider vehicleBoundary;
    [Tooltip("Obstaculos adicionales, incluso sin Collider. Los colliders de la escena tambien se comprueban.")]
    public NavMeshObstacle[] vehicleObstacles = new NavMeshObstacle[0];
    [Tooltip("Capas fisicas que bloquean el vehiculo. Los triggers y los colliders propios se ignoran.")]
    public LayerMask obstacleLayers = ~0;

    [Header("Ruedas")]
    public bool isBackWheelAxis = true;
    [Tooltip("Pivote central del eje trasero completo. Su altura sobre el suelo define el radio de rodadura.")]
    public Transform backWheelAxis;
    [Tooltip("Ruedas traseras individuales cuando no existe un eje comun. Se utiliza su centro medio.")]
    public Transform[] backWheelAxisArray = new Transform[0];
    [Tooltip("Pivote de rodadura y direccion de la rueda delantera izquierda.")]
    public Transform leftWheel;
    [Tooltip("Pivote de rodadura y direccion de la rueda delantera derecha.")]
    public Transform rightWheel;

    [Header("Velocidades (m/s) y aceleraciones (m/s2)")]
    [Min(0.01f)] public float vehicleVelocity = 2f;
    [Min(0.01f)] public float vehicleBackVelocity = 1f;
    [Min(0.01f)] public float vehicleAceleration = 1f;
    [Min(0.01f)] public float vehicleBackAceleration = 0.7f;
    [Min(0.01f)] public float vehicleMaxVelocity = 4f;
    [SerializeField, Range(-1f, 1f), Tooltip("Dot minimo con el destino para utilizar velocidad maxima. 0.95 equivale aproximadamente a 18 grados.")]
    private float maxFacingDot = 0.95f;
    [Min(0f), Tooltip("Distancia restante por la ruta necesaria para usar velocidad maxima (m).")]
    public float longDistance = 12f;

    [Header("Direccion y frenado")]
    [Min(0.1f), Tooltip("Radio minimo medido desde el centro del eje trasero (m).")]
    public float minTurnRadius = 3f;
    [Min(0.1f), Tooltip("Velocidad angular maxima de la carroceria (grados/s). Nunca gira sin desplazarse.")]
    public float turnVelocity = 30f;
    [Min(0f), Tooltip("Distancia restante por la ruta a partir de la cual frena para llegar (m).")]
    public float stoppingDistance = 4f;
    [Min(0.01f), Tooltip("Margen de llegada respecto a la posicion del vehicleParent (m).")]
    public float stoppingDistanceTolerance = 0.15f;

    [Header("Direccion visual ruedas")]
    [Min(0.01f)]
    public float steeringSmoothTime = 0.12f;

    [Header("Maniobras y limites")]
    [Min(0.1f), Tooltip("Distancia de anticipacion para seguir la ruta (m). Mayor: curvas suaves; menor: seguimiento mas cerrado.")]
    public float lookAheadDistance = 2f;
    [Min(0.05f), Tooltip("Intervalo entre recalculos de ruta durante la marcha (s). No se recalcula con el motor apagado.")]
    public float repathInterval = 0.5f;
    [Min(1f), Tooltip("Segundos sin reducir la distancia restante antes de abandonar. No cuenta la pausa solicitada con autoBrake.")]
    public float maxNoProgressTime = 20f;
    [Min(1), Tooltip("Numero maximo de entradas en marcha atras por intento de arranque.")]
    public int maxReverseManeuvers = 8;
    [Min(0.1f), Tooltip("Recorrido minimo antes de cambiar de sentido voluntariamente (m). Un obstaculo puede interrumpirlo.")]
    public float minManeuverDistance = 1f;
    [Min(0.2f), Tooltip("Recorrido maximo de una marcha atras antes de intentar avanzar (m).")]
    public float maxReverseDistance = 5f;
    [Min(1f), Tooltip("Duracion maxima de una marcha atras (s). Si no puede avanzar despues, se detiene.")]
    public float maxReverseTime = 10f;

    [Header("Estado (solo lectura)")]
    [SerializeField] private float currentVelocity;
    [SerializeField] private float remainingDistance;
    [SerializeField] private bool automaticBraking;
    [SerializeField] private int reverseManeuvers;
    [SerializeField] private string state = "Parado";

    private sealed class Wheel
    {
        public Transform transform;
        public Quaternion rest;
        public Vector3 axle;
        public Vector3 up;
        public Vector3 position;
        public float radius;
        public float spin;
        public bool steering;
        public float currentSteering;
        public float steeringVelocity;
    }

    private readonly List<Wheel> wheels = new List<Wheel>();
    private readonly Collider[] overlaps = new Collider[64];
    private readonly RaycastHit[] casts = new RaycastHit[64];
    private NavMeshPath path;
    private NavMeshQueryFilter filter;
    private Vector3[] corners;
    private Vector3 localForward, localRight, up, rearLocal, goal;
    private Vector3 navMeshHeightOffset;
    private Vector3 boxLocalCenter, boxExtents;
    private Quaternion boxLocalRotation;
    private float wheelbase, halfTrack, nextRepath, nextPlan, curvature, pendingCurvature;
    private float maneuverDistance, maneuverTime, bestRemaining, noProgressTime;
    private int driveDirection = 1, requestedDirection = 1;
    private bool running, failing;
    private string failureReason;
    private string travelBlockReason;
    private const float Skin = 0.025f;

    private void Reset()
    {
        vehicleParent = transform;
        vehicleNavMeshAgent = GetComponent<NavMeshAgent>();
        if (vehicleNavMeshAgent == null) vehicleNavMeshAgent = gameObject.AddComponent<NavMeshAgent>();
        vehicleNavMeshAgent.enabled = false;
        vehicleBoundary = GetComponent<BoxCollider>();
        if (vehicleBoundary == null) vehicleBoundary = gameObject.AddComponent<BoxCollider>();
    }

    private void Awake()
    {
        if (vehicleParent == null) vehicleParent = transform;
        if (vehicleNavMeshAgent == null)
        {
            vehicleNavMeshAgent = vehicleParent.GetComponent<NavMeshAgent>();
            if (vehicleNavMeshAgent == null) vehicleNavMeshAgent = vehicleParent.gameObject.AddComponent<NavMeshAgent>();
        }
        if (vehicleBoundary == null)
        {
            vehicleBoundary = GetComponent<BoxCollider>();
            if (vehicleBoundary == null) vehicleBoundary = gameObject.AddComponent<BoxCollider>();
        }
        vehicleNavMeshAgent.enabled = false;
        path = new NavMeshPath();
    }

    private void OnDisable()
    {
        StopVehicle(false);
    }

    private void FixedUpdate()
    {
        if (!isEngineOn)
        {
            if (running) StopVehicle(false);
            return;
        }
        if (!running && !StartVehicle()) return;
        float dt = Time.fixedDeltaTime;
        if (vehicleParent == null || vehicleBoundary == null || vehicleNavMeshAgent == null
            || !vehicleNavMeshAgent.enabled || !vehicleNavMeshAgent.isOnNavMesh)
        {
            StopVehicle(true);
            return;
        }
        if (vechicleDestiny == null || vehicleNavMeshSurface == null || !vehicleNavMeshSurface.isActiveAndEnabled)
            failing = true;

        Physics.SyncTransforms();
        if (!failing && Time.time >= nextRepath)
        {
            if (!CalculateRoute()) failing = true;
            nextRepath = Time.time + Mathf.Max(0.05f, repathInterval);
        }
        remainingDistance = RouteDistance(vehicleParent.position);
        if (!failing && remainingDistance <= stoppingDistanceTolerance)
        {
            string destinationName = vechicleDestiny.name;
            StopVehicle(false);
            Debug.Log("VehicleNavMesh: Destino alcanzado: " + destinationName, this);
            return;
        }

        if (!failing && !autoBrake && requestedDirection == driveDirection && Time.time >= nextPlan)
        {
            if (!PlanManeuver()) failing = true;
            nextPlan = Time.time + 0.2f;
        }

        bool changingDirection = requestedDirection != driveDirection;
        float speed = Mathf.Abs(currentVelocity);
        float effectiveCurvature = LimitCurvature(curvature, speed);
        float brakeDistance = speed * speed / (2f * Mathf.Max(0.01f, vehicleAceleration));
        float probeDistance = Mathf.Max(0.25f, brakeDistance + speed * dt + 0.15f);
        float clearDistance = ClearTravel(vehicleParent.position, vehicleParent.rotation,
            effectiveCurvature, driveDirection, probeDistance);
        bool obstacleAhead = clearDistance + Skin < probeDistance;
        bool approachingGoal = remainingDistance <= Mathf.Max(stoppingDistance, brakeDistance + stoppingDistanceTolerance);
        automaticBraking = failing || changingDirection || approachingGoal || obstacleAhead;

        float targetSpeed = ChooseSpeed();
        if (autoBrake || failing || changingDirection) targetSpeed = 0f;
        else
        {
            if (approachingGoal)
            {
                // Perfil sqrt: se frena sobre la longitud restante de la ruta, no en linea recta.
                float usable = Mathf.Max(0f, remainingDistance - stoppingDistanceTolerance);
                float arrivalDeceleration = Mathf.Min(Mathf.Max(0.01f, vehicleAceleration),
                    vehicleVelocity * vehicleVelocity / (2f * Mathf.Max(0.1f, stoppingDistance)));
                targetSpeed = Mathf.Min(targetSpeed, Mathf.Sqrt(2f * arrivalDeceleration * usable));
            }
            if (obstacleAhead)
                targetSpeed = Mathf.Min(targetSpeed, Mathf.Sqrt(2f * Mathf.Max(0.01f, vehicleAceleration)
                    * Mathf.Max(0f, clearDistance - 0.1f)));
        }
        float acceleration = targetSpeed < speed ? vehicleAceleration
            : driveDirection > 0 ? vehicleAceleration : vehicleBackAceleration;
        float newSpeed = Mathf.MoveTowards(speed, targetSpeed, Mathf.Max(0.01f, acceleration) * dt);
        float distance = (speed + newSpeed) * 0.5f * dt;
        float allowed = ClearTravel(vehicleParent.position, vehicleParent.rotation,
            LimitCurvature(curvature, Mathf.Max(speed, newSpeed)), driveDirection, distance);
        bool collision = allowed + 0.0001f < distance;
        float travelled = Mathf.Min(distance, allowed);
        if (travelled > 0.00001f)
        {
            effectiveCurvature = LimitCurvature(curvature, Mathf.Max(speed, newSpeed));
            Integrate(vehicleParent.position, vehicleParent.rotation, travelled * driveDirection,
                effectiveCurvature, out Vector3 position, out Quaternion rotation);
            vehicleParent.SetPositionAndRotation(position, rotation);
            vehicleNavMeshAgent.nextPosition = NavigationPosition(position);
            AnimateWheels(travelled * driveDirection, effectiveCurvature);
            maneuverDistance += travelled;
        }
        currentVelocity = newSpeed * driveDirection;
        if (collision)
        {
            // Incluye el caso de distancia de frenado insuficiente: parada inmediata al contacto.
            StopVehicle(true);
            return;
        }
        if (failing && newSpeed < 0.001f)
        {
            StopVehicle(true);
            return;
        }
        if (changingDirection && newSpeed < 0.001f)
        {
            driveDirection = requestedDirection;
            curvature = pendingCurvature;
            maneuverDistance = 0f;
            maneuverTime = 0f;
            if (driveDirection < 0 && ++reverseManeuvers > Mathf.Max(1, maxReverseManeuvers)) failing = true;
        }
        if (!autoBrake)
        {
            maneuverTime += dt;
            if (remainingDistance < bestRemaining - 0.1f)
            {
                bestRemaining = remainingDistance;
                noProgressTime = 0f;
            }
            else noProgressTime += dt;
            if (noProgressTime >= Mathf.Max(1f, maxNoProgressTime)) failing = true;
        }
        state = failing ? "Frenando por fallo" : autoBrake ? "Freno externo"
            : changingDirection ? "Cambiando de sentido" : driveDirection < 0 ? "Marcha atras" : "Avance";
    }

    private bool StartVehicle()
    {
        failureReason = null;
        Debug.Log("VehicleNavMesh: Vehículo arrancando a Destino", this);
        if (!PrepareGeometry())
        {
            StopVehicle(true);
            return false;
        }
        filter = new NavMeshQueryFilter { agentTypeID = vehicleNavMeshSurface.agentTypeID,
            areaMask = vehicleNavMeshAgent.areaMask };
        // Validar el suelo sin invocar metodos que requieren un agente activo.
        // No teletransportar desde fuera del pavimento para ocultar un montaje incorrecto.
        if (!NavMesh.SamplePosition(vehicleParent.position, out NavMeshHit initialGround,
            Mathf.Max(0.01f, navMeshHeightTolerance), filter)
            || Vector3.ProjectOnPlane(initialGround.position - vehicleParent.position, up).sqrMagnitude > 0.0025f)
        {
            StopVehicle(true, "Vehicle Parent no esta sobre un NavMesh compatible. Revisa Bake, Agent Type y Area Mask.");
            return false;
        }
        // La malla horneada puede quedar unos centimetros sobre el pavimento visual.
        // Consultar en su plano, pero conservar el modelo y los radios de ruedas en el plano fisico.
        navMeshHeightOffset = up * Vector3.Dot(initialGround.position - vehicleParent.position, up);
        vehicleNavMeshAgent.enabled = false;
        vehicleNavMeshAgent.agentTypeID = filter.agentTypeID;
        vehicleNavMeshAgent.updatePosition = false;
        vehicleNavMeshAgent.updateRotation = false;
        vehicleNavMeshAgent.updateUpAxis = false;
        vehicleNavMeshAgent.autoTraverseOffMeshLink = false;
        vehicleNavMeshAgent.autoRepath = false;
        vehicleNavMeshAgent.autoBraking = false;
        vehicleNavMeshAgent.enabled = true;
        if (!vehicleNavMeshAgent.isActiveAndEnabled || !vehicleNavMeshAgent.isOnNavMesh)
        {
            StopVehicle(true, "El agente no se ha vinculado al NavMesh. Revisa su posicion y Base Offset.");
            return false;
        }
        // GetAreaCost exige que el agente ya este habilitado y vinculado al NavMesh.
        for (int i = 0; i < 32; i++) filter.SetAreaCost(i, vehicleNavMeshAgent.GetAreaCost(i));
        vehicleNavMeshAgent.nextPosition = NavigationPosition(vehicleParent.position);
        if (!CalculateRoute())
        {
            StopVehicle(true);
            return false;
        }
        vehicleNavMeshAgent.isStopped = true;
        vehicleNavMeshAgent.nextPosition = NavigationPosition(vehicleParent.position);
        running = true;
        failing = false;
        currentVelocity = 0f;
        curvature = pendingCurvature = 0f;
        driveDirection = requestedDirection = 1;
        reverseManeuvers = 0;
        maneuverDistance = minManeuverDistance;
        maneuverTime = noProgressTime = 0f;
        remainingDistance = bestRemaining = RouteDistance(vehicleParent.position);
        nextRepath = Time.time + Mathf.Max(0.05f, repathInterval);
        nextPlan = 0f;
        return true;
    }

    private bool PrepareGeometry()
    {
        if (vehicleParent == null) return Reject("Falta Vehicle Parent.");
        if (vehicleBoundary == null) return Reject("Falta Vehicle Boundary.");
        if (vehicleNavMeshAgent == null) return Reject("Falta Vehicle Nav Mesh Agent.");
        if (vehicleNavMeshSurface == null) return Reject("Falta Vehicle Nav Mesh Surface.");
        if (!vehicleNavMeshSurface.isActiveAndEnabled) return Reject("La superficie NavMesh esta desactivada.");
        if (vehicleNavMeshSurface.navMeshData == null) return Reject("La superficie no tiene NavMesh horneado. Ejecuta Bake.");
        if (vechicleDestiny == null) return Reject("Falta Vechicle Destiny.");
        if (vehicleNavMeshAgent.transform != vehicleParent) return Reject("El agente debe estar en el objeto Vehicle Parent.");
        if (leftWheel == null || rightWheel == null) return Reject("Falta asignar alguna rueda delantera.");
        if (!vehicleBoundary.transform.IsChildOf(vehicleParent)) return Reject("Vehicle Boundary debe pertenecer a Vehicle Parent o a un hijo.");
        localForward = Vector3.ProjectOnPlane(forwardDirection, Vector3.up).normalized;
        if (localForward.sqrMagnitude < 0.5f) return Reject("Forward Direction no tiene direccion horizontal.");
        Vector3 scale = vehicleParent.lossyScale;
        if (scale.x <= 0f || Mathf.Abs(scale.x - scale.y) > 0.001f || Mathf.Abs(scale.x - scale.z) > 0.001f)
            return Reject("Vehicle Parent requiere escala positiva y uniforme.");
        up = vehicleParent.up;
        // Este controlador no simula pendientes ni peraltes.
        if (Vector3.Dot(up, Vector3.up) < 0.999f) return Reject("Vehicle Parent debe estar vertical, sin inclinacion lateral o longitudinal.");
        localRight = Vector3.Cross(Vector3.up, localForward);
        if (isBackWheelAxis)
        {
            if (backWheelAxis == null) return Reject("Is Back Wheel Axis esta activo pero falta Back Wheel Axis.");
            rearLocal = vehicleParent.InverseTransformPoint(backWheelAxis.position);
        }
        else
        {
            if (backWheelAxisArray == null || backWheelAxisArray.Length < 2) return Reject("Asigna al menos dos ruedas traseras en Back Wheel Axis Array.");
            rearLocal = Vector3.zero;
            foreach (Transform wheel in backWheelAxisArray)
            {
                if (wheel == null) return Reject("Back Wheel Axis Array contiene una referencia vacia.");
                rearLocal += vehicleParent.InverseTransformPoint(wheel.position);
            }
            rearLocal /= backWheelAxisArray.Length;
        }
        rearLocal.y = 0f;
        Vector3 front = (leftWheel.position + rightWheel.position) * 0.5f;
        wheelbase = Vector3.Dot(front - vehicleParent.TransformPoint(rearLocal), vehicleParent.TransformDirection(localForward));
        halfTrack = Mathf.Abs(Vector3.Dot(rightWheel.position - leftWheel.position,
            vehicleParent.TransformDirection(localRight))) * 0.5f;
        if (wheelbase < 0.05f) return Reject("Las ruedas delanteras deben estar delante del eje trasero segun Forward Direction.");
        // Capturar una sola vez evita acumular la direccion como pose inicial al rearrancar.
        if (wheels.Count == 0)
        {
            HashSet<Transform> used = new HashSet<Transform>();
            if (!AddWheel(leftWheel, true, used) || !AddWheel(rightWheel, true, used)) return ClearWheels();
            if (isBackWheelAxis)
            {
                if (!AddWheel(backWheelAxis, false, used)) return ClearWheels();
            }
            else foreach (Transform wheel in backWheelAxisArray)
                if (!AddWheel(wheel, false, used)) return ClearWheels();
        }
        foreach (Wheel wheel in wheels) if (wheel.transform == null) return Reject("Se ha destruido una rueda. Reasigna las referencias y reinicia Play.");
        boxLocalCenter = vehicleParent.InverseTransformPoint(vehicleBoundary.transform.TransformPoint(vehicleBoundary.center));
        boxLocalRotation = Quaternion.Inverse(vehicleParent.rotation) * vehicleBoundary.transform.rotation;
        boxExtents = Vector3.Scale(vehicleBoundary.size * 0.5f, Abs(vehicleBoundary.transform.lossyScale));
        if (Vector3.Dot(vehicleBoundary.transform.up, up) <= 0.999f)
            return Reject("Vehicle Boundary debe estar vertical.");
        if (boxExtents.x <= Skin || boxExtents.y <= Skin || boxExtents.z <= Skin)
            return Reject("Vehicle Boundary tiene una dimension demasiado pequena (minimo 0.05 m).");
        return true;
    }

    private bool ClearWheels() { wheels.Clear(); return false; }

    private bool AddWheel(Transform wheel, bool steering, HashSet<Transform> used)
    {
        if (!wheel.IsChildOf(vehicleParent) || wheel == vehicleParent || !used.Add(wheel))
            return Reject("La rueda " + wheel.name + " debe ser un hijo de Vehicle Parent y no estar duplicada.");
        foreach (Transform other in used)
            if (other != wheel && (wheel.IsChildOf(other) || other.IsChildOf(wheel)))
                return Reject("Las referencias de ruedas no pueden contenerse entre si: " + wheel.name + " / " + other.name);
        float radius = Vector3.Dot(wheel.position - vehicleParent.position, up);
        if (radius < 0.01f) return Reject("El pivote de " + wheel.name + " debe estar por encima del plano de Vehicle Parent para deducir su radio.");
        wheels.Add(new Wheel { transform = wheel, rest = wheel.localRotation,
            axle = wheel.InverseTransformDirection(vehicleParent.TransformDirection(localRight)),
            up = wheel.InverseTransformDirection(up), radius = radius, steering = steering,
            position = vehicleParent.InverseTransformPoint(wheel.position) });
        return true;
    }

    private bool CalculateRoute()
    {
        if (vechicleDestiny == null) return Reject("Falta Vechicle Destiny.");
        Vector3 target = vechicleDestiny.position;
        if (projectDestinationToGround)
        {
            target -= up * Vector3.Dot(target - vehicleParent.position, up);
            target = NavigationPosition(target);
        }
        float tolerance = Mathf.Max(0.01f, destinationSampleDistance);
        if (!NavMesh.SamplePosition(target, out NavMeshHit destination, tolerance, filter))
            return Reject("No hay NavMesh cerca del destino " + vechicleDestiny.name + " en " + target.ToString("F2")
                + ". Revisa su posicion, Project Destination To Ground y el horneado.");
        if (!NavMesh.SamplePosition(NavigationPosition(vehicleParent.position), out NavMeshHit start, 0.08f, filter))
            return Reject("No hay NavMesh bajo Vehicle Parent.");
        if (Mathf.Abs(Vector3.Dot(destination.position - NavigationPosition(vehicleParent.position), up)) > 0.08f)
            return Reject("El destino pertenece a otra altura de pavimento. Este controlador requiere un plano horizontal.");
        if (!NavMesh.CalculatePath(start.position, destination.position, filter, path)
            || path.status != NavMeshPathStatus.PathComplete)
            return Reject("No hay una ruta completa entre el vehiculo y el destino (zonas desconectadas u obstaculos).");
        corners = path.corners;
        if (corners.Length == 0) return Reject("El NavMesh ha devuelto una ruta vacia.");
        // El seguimiento y las distancias usan el plano del modelo; el agente conserva la ruta NavMesh original.
        for (int i = 0; i < corners.Length; i++) corners[i] -= navMeshHeightOffset;
        goal = destination.position - navMeshHeightOffset;
        vehicleNavMeshAgent.isStopped = true;
        if (!vehicleNavMeshAgent.SetPath(path)) return Reject("El agente no ha podido aceptar la ruta calculada.");
        return true;
    }

    private bool Reject(string reason)
    {
        failureReason = reason;
        return false;
    }

    private Vector3 NavigationPosition(Vector3 modelPosition) => modelPosition + navMeshHeightOffset;

    private float RouteDistance(Vector3 position)
    {
        if (corners == null || corners.Length == 0) return float.PositiveInfinity;
        ClosestRoutePoint(position, out int segment, out Vector3 nearest);
        float distance = Vector3.Distance(position, nearest);
        for (int i = segment + 1; i < corners.Length; i++)
        {
            distance += Vector3.Distance(nearest, corners[i]);
            nearest = corners[i];
        }
        return distance;
    }

    private void ClosestRoutePoint(Vector3 position, out int segment, out Vector3 nearest)
    {
        segment = 0;
        nearest = corners[0];
        float best = float.PositiveInfinity;
        for (int i = 0; i < corners.Length - 1; i++)
        {
            Vector3 edge = corners[i + 1] - corners[i];
            Vector3 point = corners[i] + edge * Mathf.Clamp01(Vector3.Dot(position - corners[i], edge) / Mathf.Max(0.00001f, edge.sqrMagnitude));
            float score = (position - point).sqrMagnitude;
            if (score < best) { best = score; segment = i; nearest = point; }
        }
    }

    private Vector3 SteeringTarget()
    {
        ClosestRoutePoint(vehicleParent.position, out int segment, out Vector3 point);
        float distance = Mathf.Max(0.1f, lookAheadDistance);
        for (int i = segment + 1; i < corners.Length; i++)
        {
            float length = Vector3.Distance(point, corners[i]);
            if (length >= distance) return Vector3.MoveTowards(point, corners[i], distance);
            distance -= length;
            point = corners[i];
        }
        return goal;
    }

    private float MaxCurvature => 1f / Mathf.Max(0.1f, minTurnRadius, halfTrack + 0.1f);

    private float LimitCurvature(float value, float speed)
    {
        float limit = Mathf.Min(MaxCurvature, Mathf.Max(0.1f, turnVelocity) * Mathf.Deg2Rad / Mathf.Max(0.01f, speed));
        return Mathf.Clamp(value, -limit, limit);
    }

    private bool PlanManeuver()
    {
        Vector3 target = SteeringTarget();
        Vector3 rear = vehicleParent.TransformPoint(rearLocal);
        Vector3 offset = Vector3.ProjectOnPlane(target - rear, up);
        Vector3 right = vehicleParent.TransformDirection(localRight);
        float desired = Mathf.Clamp(2f * Vector3.Dot(offset, right) / Mathf.Max(0.01f, offset.sqrMagnitude), -MaxCurvature, MaxCurvature);
        float horizon = Mathf.Min(Mathf.Clamp(Mathf.Max(wheelbase, lookAheadDistance), 1f, 4f),
            Mathf.Max(0.1f, Vector3.Distance(vehicleParent.position, target)));
        bool reverseExpired = driveDirection < 0 && (maneuverDistance >= maxReverseDistance || maneuverTime >= maxReverseTime);
        float bestScore = float.PositiveInfinity;
        int chosen = driveDirection;
        float chosenCurve = curvature;
        for (int direction = 1; direction >= -1; direction -= 2)
        {
            if (direction < 0 && (reverseExpired || (driveDirection > 0 && reverseManeuvers >= maxReverseManeuvers))) continue;
            if (direction != driveDirection && maneuverDistance < minManeuverDistance && !reverseExpired) continue;
            for (int i = 0; i < 10; i++)
            {
                float candidate = i == 9 ? desired : MaxCurvature * (i - 4) / 4f;
                candidate = LimitCurvature(candidate, Mathf.Abs(currentVelocity));
                float travel = ClearTravel(vehicleParent.position, vehicleParent.rotation, candidate, direction, horizon);
                if (travel < Mathf.Min(0.25f, horizon)) continue;
                Integrate(vehicleParent.position, vehicleParent.rotation, direction * travel, candidate,
                    out Vector3 position, out Quaternion rotation);
                Vector3 toTarget = Vector3.ProjectOnPlane(target - position, up);
                float facing = toTarget.sqrMagnitude > 0.01f
                    ? Vector3.Angle(rotation * localForward, toTarget) * Mathf.Deg2Rad : 0f;
                float score = toTarget.magnitude + Mathf.Min(minTurnRadius * 0.7f, offset.magnitude) * facing
                    + (horizon - travel) * 2f + (direction < 0 ? 0.25f : 0f)
                    + (direction != driveDirection ? 0.3f : 0f) + Mathf.Abs(candidate - curvature) * 0.1f;
                if (score < bestScore) { bestScore = score; chosen = direction; chosenCurve = candidate; }
            }
        }
        // Si el minimo de recorrido impide escapar de un bloqueo, permitir un cambio de sentido.
        if (float.IsPositiveInfinity(bestScore) && maneuverDistance < minManeuverDistance)
        {
            maneuverDistance = minManeuverDistance;
            return PlanManeuver();
        }
        if (float.IsPositiveInfinity(bestScore))
            return Reject("No hay maniobra libre. " + (travelBlockReason ?? "Se han agotado los limites de maniobra."));
        requestedDirection = chosen;
        pendingCurvature = chosenCurve;
        // Mantener la curva anterior mientras frena para invertir la marcha.
        if (chosen == driveDirection || Mathf.Abs(currentVelocity) < 0.001f) curvature = chosenCurve;
        return true;
    }

    private float ChooseSpeed()
    {
        if (driveDirection < 0) return Mathf.Max(0.01f, vehicleBackVelocity);
        float facing = Vector3.Dot(vehicleParent.TransformDirection(localForward), (goal - vehicleParent.position).normalized);
        float speed = remainingDistance > longDistance && facing >= maxFacingDot ? vehicleMaxVelocity : vehicleVelocity;
        // El limite angular tambien reduce la velocidad en curvas; no se abre el radio por exceso de velocidad.
        if (Mathf.Abs(curvature) > 0.0001f)
            speed = Mathf.Min(speed, Mathf.Max(0.1f, turnVelocity) * Mathf.Deg2Rad / Mathf.Abs(curvature));
        return Mathf.Max(0.01f, speed);
    }

    private void Integrate(Vector3 position, Quaternion rotation, float distance, float curve,
        out Vector3 nextPosition, out Quaternion nextRotation)
    {
        Vector3 rearOffset = rotation * Vector3.Scale(rearLocal, vehicleParent.lossyScale);
        Vector3 rear = position + rearOffset;
        if (Mathf.Abs(curve) < 0.00001f)
        {
            nextRotation = rotation;
            nextPosition = position + rotation * localForward * distance;
            return;
        }
        Vector3 center = rear + rotation * localRight / curve;
        Quaternion turn = Quaternion.AngleAxis(distance * curve * Mathf.Rad2Deg, up);
        nextRotation = turn * rotation;
        nextPosition = center + turn * (rear - center) - nextRotation * Vector3.Scale(rearLocal, vehicleParent.lossyScale);
    }

    private void AnimateWheels(float distance, float curve)
    {
        foreach (Wheel wheel in wheels)
        {
            if (wheel.transform == null) continue;

            Vector3 relative = Vector3.Scale(
                wheel.position - rearLocal,
                vehicleParent.lossyScale);

            float x = Vector3.Dot(relative, localRight);
            float z = Vector3.Dot(relative, localForward);

            float longitudinal = 1f - curve * x;
            float lateral = curve * z;

            float targetSteering = wheel.steering
                ? Mathf.Atan2(lateral, longitudinal) * Mathf.Rad2Deg
                : 0f;

            wheel.currentSteering = Mathf.SmoothDampAngle(
                wheel.currentSteering,
                targetSteering,
                ref wheel.steeringVelocity,
                steeringSmoothTime);

            float factor = wheel.steering
                ? Mathf.Sqrt(longitudinal * longitudinal + lateral * lateral)
                : longitudinal;

            wheel.spin = Mathf.Repeat(
                wheel.spin + distance * factor / wheel.radius * Mathf.Rad2Deg,
                360f);

            wheel.transform.localRotation =
                wheel.rest
                * Quaternion.AngleAxis(wheel.currentSteering, wheel.up)
                * Quaternion.AngleAxis(wheel.spin, wheel.axle);
        }
    }

    private float ClearTravel(Vector3 start, Quaternion rotation, float curve, int direction, float distance)
    {
        travelBlockReason = null;
        if (distance <= 0f) return 0f;
        float travelled = 0f;
        Vector3 previous = start;
        Quaternion previousRotation = rotation;
        // Tramos cortos de arco + barrido de caja: tambien detecta paredes finas entre fotogramas.
        int steps = Mathf.Clamp(Mathf.CeilToInt(distance / 0.15f), 1, 256);
        for (int i = 1; i <= steps; i++)
        {
            float nextDistance = distance * i / steps;
            Integrate(start, rotation, direction * nextDistance, curve, out Vector3 next, out Quaternion nextRotation);
            Vector3 navNext = NavigationPosition(next);
            if (!NavMesh.SamplePosition(navNext, out NavMeshHit sample, 0.08f, filter)
                || (sample.position - navNext).sqrMagnitude > 0.0064f)
            { travelBlockReason = "No hay NavMesh en " + navNext.ToString("F3"); break; }
            if (NavMesh.Raycast(NavigationPosition(previous), navNext, out NavMeshHit edge, filter))
            { travelBlockReason = "Borde de NavMesh en " + edge.position.ToString("F3"); break; }
            if (!BodyClear(previous, previousRotation, next, nextRotation)) break;
            travelled = nextDistance;
            previous = next;
            previousRotation = nextRotation;
        }
        return travelled;
    }

    private Vector3 BoxCenter(Vector3 position, Quaternion rotation)
    {
        return position + rotation * Vector3.Scale(boxLocalCenter, vehicleParent.lossyScale);
    }

    private bool BodyClear(Vector3 previous, Quaternion previousRotation, Vector3 next, Quaternion nextRotation)
    {
        Vector3 center = BoxCenter(next, nextRotation);
        Quaternion rotation = nextRotation * boxLocalRotation;
        // Elevar ligeramente la base evita tratar el pavimento de apoyo como una colision.
        Vector3 extents = boxExtents;
        extents.y = Mathf.Max(0.001f, extents.y - Skin);
        center += up * Skin;
        int count = Physics.OverlapBoxNonAlloc(center, extents, overlaps, rotation, obstacleLayers, QueryTriggerInteraction.Ignore);
        if (count == overlaps.Length) { travelBlockReason = "Demasiados colliders en la caja de comprobacion."; return false; }
        for (int i = 0; i < count; i++) if (!OwnCollider(overlaps[i]))
        { travelBlockReason = "Vehicle Boundary solapa el collider: " + overlaps[i].name; return false; }
        Vector3 previousCenter = BoxCenter(previous, previousRotation) + up * Skin;
        Vector3 delta = center - previousCenter;
        float length = delta.magnitude;
        // Inflar horizontalmente por el arco de rotacion cubre el volumen barrido por las esquinas.
        float margin = Quaternion.Angle(previousRotation, nextRotation) * Mathf.Deg2Rad * boxExtents.magnitude;
        Vector3 sweepExtents = extents + new Vector3(margin, 0f, margin);
        if (length > 0.00001f)
        {
            count = Physics.BoxCastNonAlloc(previousCenter, sweepExtents, delta / length, casts,
                previousRotation * boxLocalRotation, length, obstacleLayers, QueryTriggerInteraction.Ignore);
            if (count == casts.Length) { travelBlockReason = "Demasiados colliders en el barrido."; return false; }
            for (int i = 0; i < count; i++) if (!OwnCollider(casts[i].collider))
            { travelBlockReason = "El barrido de Vehicle Boundary encuentra: " + casts[i].collider.name; return false; }
        }
        if (vehicleObstacles != null)
            foreach (NavMeshObstacle obstacle in vehicleObstacles)
            {
                if (obstacle == null || !obstacle.isActiveAndEnabled || obstacle.transform.IsChildOf(vehicleParent)) continue;
                Vector3 obstacleSize = obstacle.shape == NavMeshObstacleShape.Box ? obstacle.size
                    : new Vector3(obstacle.radius * 2f, Mathf.Max(obstacle.height, obstacle.radius * 2f), obstacle.radius * 2f);
                Vector3 otherExtents = Vector3.Scale(obstacleSize * 0.5f, Abs(obstacle.transform.lossyScale));
                Vector3 otherCenter = obstacle.transform.TransformPoint(obstacle.center);
                // Caja envolvente conservadora para capsulas; SAT 3D tambien admite obstaculos inclinados.
                if (BoxesOverlap((center + previousCenter) * 0.5f, sweepExtents +
                    Abs(Quaternion.Inverse(rotation) * delta) * 0.5f, rotation,
                    otherCenter, otherExtents, obstacle.transform.rotation))
                { travelBlockReason = "El volumen encuentra NavMeshObstacle: " + obstacle.name; return false; }
            }
        return true;
    }

    private bool OwnCollider(Collider collider)
    {
        return collider == null || collider == vehicleBoundary || collider.transform.IsChildOf(vehicleParent);
    }

    private static bool BoxesOverlap(Vector3 a, Vector3 ae, Quaternion ar, Vector3 b, Vector3 be, Quaternion br)
    {
        Vector3 delta = b - a;
        for (int i = 0; i < 15; i++)
        {
            Vector3 axis;
            if (i < 3) axis = ar * Axis(i);
            else if (i < 6) axis = br * Axis(i - 3);
            else axis = Vector3.Cross(ar * Axis((i - 6) / 3), br * Axis((i - 6) % 3));
            if (axis.sqrMagnitude < 0.000001f) continue;
            float radiusA = Vector3.Dot(ae, Abs(Quaternion.Inverse(ar) * axis));
            float radiusB = Vector3.Dot(be, Abs(Quaternion.Inverse(br) * axis));
            if (Mathf.Abs(Vector3.Dot(delta, axis)) > radiusA + radiusB) return false;
        }
        return true;
    }

    private static Vector3 Axis(int index) => index == 0 ? Vector3.right : index == 1 ? Vector3.up : Vector3.forward;
    private static Vector3 Abs(Vector3 v) => new Vector3(Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));

#if UNITY_EDITOR
    internal string DiagnoseMovement()
    {
        if (running) return "Diagnostico de maniobra omitido: motor activo.";
        if (!PrepareGeometry()) return "Configuracion: " + failureReason;
        filter = new NavMeshQueryFilter { agentTypeID = vehicleNavMeshSurface.agentTypeID,
            areaMask = vehicleNavMeshAgent.areaMask };
        if (!NavMesh.SamplePosition(vehicleParent.position, out NavMeshHit ground, navMeshHeightTolerance, filter))
            return "No se encuentra NavMesh bajo el vehiculo.";
        navMeshHeightOffset = up * Vector3.Dot(ground.position - vehicleParent.position, up);
        Physics.SyncTransforms();
        var report = new System.Text.StringBuilder();
        report.AppendLine("Caja centro=" + BoxCenter(vehicleParent.position, vehicleParent.rotation).ToString("F4")
            + "; semiejes=" + boxExtents.ToString("F4"));
        foreach (int direction in new[] { 1, -1 })
        {
            float free = ClearTravel(vehicleParent.position, vehicleParent.rotation, 0f, direction, 0.5f);
            report.AppendLine("Sentido=" + direction + "; metros libres=" + free
                + "; bloqueo=" + (travelBlockReason ?? "ninguno"));
        }
        return report.ToString();
    }
#endif

    private void StopVehicle(bool failure, string reason = null)
    {
        if (failure && string.IsNullOrEmpty(reason)) reason = failureReason;
        isEngineOn = false;
        running = false;
        failing = false;
        currentVelocity = 0f;
        automaticBraking = false;
        state = failure ? "Bloqueado: activar motor para reintentar" : "Parado";
        if (failure && !string.IsNullOrEmpty(reason)) state += ". " + reason;
        if (vehicleNavMeshAgent != null)
        {
            if (vehicleNavMeshAgent.enabled && vehicleNavMeshAgent.isOnNavMesh)
            {
                vehicleNavMeshAgent.isStopped = true;
                vehicleNavMeshAgent.ResetPath();
                vehicleNavMeshAgent.velocity = Vector3.zero;
            }
            vehicleNavMeshAgent.enabled = false;
        }
        if (failure) Debug.Log("VehicleNavMesh: No es posible llegar a destino. Vehículo parado"
            + (string.IsNullOrEmpty(reason) ? "" : "\nMotivo: " + reason), this);
    }
}

#if UNITY_EDITOR
[CustomEditor(typeof(VehicleNavMesh)), CanEditMultipleObjects]
public class VehicleNavMeshEditor : Editor
{
    [InitializeOnLoadMethod]
    private static void DiagnoseOnceAfterReload()
    {
        EditorApplication.delayCall += () =>
        {
            const string key = "VehicleNavMesh.NavMeshDiagnostic.Movement.20261120";
            if (SessionState.GetBool(key, false)) return;
            SessionState.SetBool(key, true);
            foreach (VehicleNavMesh vehicle in Resources.FindObjectsOfTypeAll<VehicleNavMesh>())
                if (vehicle.gameObject.scene.IsValid() && vehicle.gameObject.scene.isLoaded)
                    Diagnose(vehicle);
        };
    }

    private static void Diagnose(VehicleNavMesh vehicle)
    {
        Transform root = vehicle.vehicleParent != null ? vehicle.vehicleParent : vehicle.transform;
        NavMeshSurface surface = vehicle.vehicleNavMeshSurface;
        if (surface == null) { Debug.Log("VehicleNavMesh DIAGNOSTICO: falta superficie.", vehicle); return; }
        int mask = vehicle.vehicleNavMeshAgent != null ? vehicle.vehicleNavMeshAgent.areaMask : NavMesh.AllAreas;
        NavMeshQueryFilter query = new NavMeshQueryFilter { agentTypeID = surface.agentTypeID, areaMask = mask };
        var report = new System.Text.StringBuilder("VehicleNavMesh DIAGNOSTICO\n");
        report.AppendLine("Escena=" + vehicle.gameObject.scene.path + "; raiz=" + root.position.ToString("F4")
            + "; superficie=" + surface.name + "; activa=" + surface.isActiveAndEnabled
            + "; datos=" + (surface.navMeshData != null) + "; tipo=" + surface.agentTypeID + "; mask=" + mask);
        report.AppendLine("Vertices NavMesh cargados=" + NavMesh.CalculateTriangulation().vertices.Length);
        foreach (float radius in new[] { 0.08f, 0.25f, 1f, 10f })
        {
            bool found = NavMesh.SamplePosition(root.position, out NavMeshHit hit, radius, query);
            report.AppendLine("Radio=" + radius + "; encontrado=" + found + (found
                ? "; punto=" + hit.position.ToString("F4") + "; diferencia=" + (hit.position - root.position).ToString("F4") : ""));
        }
        report.AppendLine(vehicle.DiagnoseMovement());
        Debug.Log(report.ToString(), vehicle);
    }

    public override void OnInspectorGUI()
    {
        serializedObject.Update();
        SerializedProperty iterator = serializedObject.GetIterator();
        bool enter = true;
        while (iterator.NextVisible(enter))
        {
            enter = false;
            SerializedProperty rearMode = serializedObject.FindProperty("isBackWheelAxis");
            if (!rearMode.hasMultipleDifferentValues &&
                ((iterator.name == "backWheelAxis" && !rearMode.boolValue)
                || (iterator.name == "backWheelAxisArray" && rearMode.boolValue))) continue;
            bool readOnly = iterator.name == "m_Script" || iterator.name == "currentVelocity"
                || iterator.name == "remainingDistance" || iterator.name == "automaticBraking"
                || iterator.name == "reverseManeuvers" || iterator.name == "state";
            if (iterator.name == "state")
                EditorGUILayout.HelpBox(iterator.stringValue, MessageType.Info);
            else
                using (new EditorGUI.DisabledScope(readOnly)) EditorGUILayout.PropertyField(iterator, true);
        }
        serializedObject.ApplyModifiedProperties();
        if (targets.Length == 1 && GUILayout.Button("Diagnosticar posicion sobre NavMesh")) Diagnose((VehicleNavMesh)target);
        EditorGUILayout.HelpBox("Pavimento plano, 1 unidad = 1 metro. Usa escala positiva y uniforme en Vehicle Parent. " +
            "Ajusta el BoxCollider a la carroceria; " +
            "su base debe coincidir con el suelo. El agente debe estar en Vehicle Parent. " +
            "Los pivotes de las ruedas deben estar a la altura de su radio. " +
            "Hornea el NavMesh para el Agent Type de la superficie y el ancho del vehiculo. " +
            "Los cambios de referencias de ruedas durante Play requieren reiniciar Play.", MessageType.Info);
        if (targets.Length == 1)
        {
            VehicleNavMesh vehicle = (VehicleNavMesh)target;
            if (vehicle.vehicleParent == null || vehicle.vehicleNavMeshSurface == null
                || vehicle.vechicleDestiny == null || vehicle.leftWheel == null || vehicle.rightWheel == null
                || (vehicle.isBackWheelAxis && vehicle.backWheelAxis == null)
                || (!vehicle.isBackWheelAxis && (vehicle.backWheelAxisArray == null || vehicle.backWheelAxisArray.Length < 2)))
                EditorGUILayout.HelpBox("Asigna raiz, superficie, destino y ruedas antes de arrancar.", MessageType.Warning);
            if (vehicle.vehicleNavMeshAgent != null && vehicle.vehicleParent != null
                && vehicle.vehicleNavMeshAgent.transform != vehicle.vehicleParent)
                EditorGUILayout.HelpBox("Vehicle Nav Mesh Agent debe estar en el mismo objeto que Vehicle Parent.", MessageType.Error);
            if (vehicle.vehicleNavMeshSurface != null && vehicle.vehicleNavMeshSurface.navMeshData == null)
                EditorGUILayout.HelpBox("La superficie todavia no tiene datos: genera su NavMesh con Bake.", MessageType.Warning);
            if (vehicle.vechicleDestiny != null)
            {
                foreach (Collider marker in vehicle.vechicleDestiny.GetComponentsInChildren<Collider>())
                {
                    if (!marker.enabled || marker.isTrigger) continue;
                    EditorGUILayout.HelpBox("El destino tiene un Collider solido. Si solo es un marcador, " +
                        "desactiva su Collider o usa Is Trigger; de lo contrario el vehiculo puede chocar con el antes de llegar.", MessageType.Warning);
                    break;
                }
            }
        }
    }
}
#endif
