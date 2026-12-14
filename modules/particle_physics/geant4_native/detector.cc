#include "G4RunManager.hh"
#include "G4VUserDetectorConstruction.hh"
#include "G4VUserPrimaryGeneratorAction.hh"
#include "G4UserEventAction.hh"
#include "G4UserSteppingAction.hh"
#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4ParticleGun.hh"
#include "G4MuonMinus.hh"
#include "G4SystemOfUnits.hh"
#include "G4Event.hh"
#include "G4Step.hh"
#include "G4StepPoint.hh"
#include "FTFP_BERT.hh"
#include "Randomize.hh"

#include <fstream>
#include <iomanip>
#include <string>

class Detector : public G4VUserDetectorConstruction {

public:

    G4VPhysicalVolume* Construct() override {

        auto* nist = G4NistManager::Instance();

        auto* vacuum = nist->FindOrBuildMaterial("G4_Galactic");
        auto* silicon = nist->FindOrBuildMaterial("G4_Si");

        auto* worldSolid = new G4Box(
            "World", 10*cm, 10*cm, 10*cm
        );

        auto* worldLogical = new G4LogicalVolume(
            worldSolid, vacuum, "World"
        );

        auto* world = new G4PVPlacement(
            nullptr, G4ThreeVector(),
            worldLogical, "World",
            nullptr, false, 0, true
        );

        auto* slabSolid = new G4Box(
            "Silicon", 5*cm, 5*cm, 0.5*mm
        );

        auto* slabLogical = new G4LogicalVolume(
            slabSolid, silicon, "Silicon"
        );

        new G4PVPlacement(
            nullptr, G4ThreeVector(),
            slabLogical, "Silicon",
            worldLogical, false, 0, true
        );

        return world;
    }
};

class PrimaryGenerator :
    public G4VUserPrimaryGeneratorAction {

    G4ParticleGun gun{1};

public:

    PrimaryGenerator() {

        gun.SetParticleDefinition(
            G4MuonMinus::MuonMinusDefinition()
        );

        gun.SetParticleEnergy(1*GeV);

        gun.SetParticlePosition(
            G4ThreeVector(0, 0, -5*mm)
        );

        gun.SetParticleMomentumDirection(
            G4ThreeVector(0, 0, 1)
        );
    }

    void GeneratePrimaries(G4Event* event) override {
        gun.GeneratePrimaryVertex(event);
    }
};

class EventAction : public G4UserEventAction {

    std::ofstream& output;

    G4double deposited = 0;
    G4int steps = 0;

public:

    explicit EventAction(std::ofstream& stream)
        : output(stream) {}

    void BeginOfEventAction(const G4Event*) override {
        deposited = 0;
        steps = 0;
    }

    void AddDeposit(G4double energy) {
        deposited += energy;
        ++steps;
    }

    void EndOfEventAction(const G4Event* event) override {

        output << event->GetEventID() + 1
               << "," << deposited / MeV
               << "," << steps << "\n";
    }
};

class SteppingAction : public G4UserSteppingAction {

    EventAction* eventAction;

public:

    explicit SteppingAction(EventAction* action)
        : eventAction(action) {}

    void UserSteppingAction(const G4Step* step) override {

        auto* volume =
            step->GetPreStepPoint()->GetPhysicalVolume();

        if (volume && volume->GetName() == "Silicon") {
            eventAction->AddDeposit(
                step->GetTotalEnergyDeposit()
            );
        }
    }
};

int main(int argc, char** argv) {

    if (argc != 3) return 2;

    int eventCount = 0;
    long seed = 0;

    try {
        std::size_t n = 0;
        eventCount = std::stoi(argv[1], &n);
        if (n != std::string(argv[1]).size()) return 2;
        seed = std::stol(argv[2], &n);
        if (n != std::string(argv[2]).size()) return 2;
    } catch (...) {
        return 2;
    }

    if (eventCount < 1 || eventCount > 1000 ||
        seed < 1 || seed > 10000) return 2;


    std::ofstream output("events.csv");

    if (!output) {
        return 1;
    }

    output << std::setprecision(17);
    output << "event_id,energy_deposit_mev,steps\n";

    auto* manager = new G4RunManager();

    manager->SetUserInitialization(new Detector());
    manager->SetUserInitialization(new FTFP_BERT());

    auto* events = new EventAction(output);

    manager->SetUserAction(new PrimaryGenerator());
    manager->SetUserAction(events);
    manager->SetUserAction(new SteppingAction(events));

    G4Random::setTheSeed(seed);

    manager->Initialize();
    manager->BeamOn(eventCount);

    delete manager;

    output.flush();

    return output.good() ? 0 : 1;
}
